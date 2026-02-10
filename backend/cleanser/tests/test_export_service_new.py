import pytest
import os
import openpyxl
from cleanser.export_service import ExportService
from clients.models import CorporateClient
from jobs.models import Job, ConciergeItem

@pytest.mark.django_db
class TestExportServiceNew:
    def test_multi_tab_export_structure(self):
        # Setup
        client = CorporateClient.objects.create(name="Test Client")
        
        # 1. Cleansed & Highlighted Job
        # Note: _highlights structure must match what implementation expects. 
        # Typically it's a list of dicts: [{'color': 'yellow', 'rule': 'Rule Name'}]
        Job.objects.create(
            job_id="JOB_HL",
            client=client,
            job_brief_date="2023-01-01",
            raw_data={"job_id": "JOB_HL", "job_subject": "Test Subject"},
            cleansed_data={
                "job_brief_date": "2023-01-01",
                "_highlights": [
                    {
                        "color": "yellow",
                        "rule": "Review Subject"
                    }
                ]
            },
            is_cleansed=True,
            is_deleted=False,
            cleansing_log=[{
                "action_type": "highlight",
                "rule_name": "Review Subject",
                "field": "job_subject",
                "message": "Subject needs review",
                "run_id": 1
            }]
        )

        # 2. Deleted by Rule Job
        Job.objects.create(
            job_id="JOB_DEL_RULE",
            client=client,
            job_brief_date="2023-01-02",
            is_deleted=True,
            raw_data={"job_id": "JOB_DEL_RULE", "job_subject": "Old Subject"},
            cleansed_data={},
            cleansing_log=[{
                "action_type": "delete",
                "rule_name": "Delete Old Jobs",
                "message": "Too old",
                "run_id": 1
            }]
        )

        # 3. Manually Deleted Job
        Job.objects.create(
            job_id="JOB_DEL_MANUAL",
            client=client,
            job_brief_date="2023-01-03",
            is_deleted=True,
            raw_data={"job_id": "JOB_DEL_MANUAL", "job_subject": "Manual Subject"},
            cleansed_data={},
            cleansing_log=[{
                "action_type": "delete",
                "rule_name": "Manual Deletion", 
                "message": "User deleted",
                "run_id": None
            }]
        )

        # 4. Concierge Item (Standard Rule Applied)
        ConciergeItem.objects.create(
            client=client,
            summary_id="CONC_1",
            concierge_item_id="CI_1",
            task_id="T_1",
            is_deleted=False,
            raw_data={"concierge_item_subject": "Dirty"},
            cleansed_data={"concierge_item_subject": "Cleaned"},
            is_cleansed=True,
            cleansing_log=[{
                "action_type": "replace",
                "rule_name": "Standard Rule",
                "field": "concierge_item_subject",
                "old_value": "Dirty",
                "new_value": "Cleaned",
                "run_id": 1
            }]
        )

        service = ExportService()
        
        # Execution
        # We expect this to return a result pointing to an .xlsx file in the future implementation
        result = service.generate_export(
            client_ids=[client.id],
            dataset_type='all',
            include_original=True,
            include_summary=True
        )

        # Currently generate_export returns {'zip_path': ...}, but we will change it to return {'filepath': ...}
        # or we check 'zip_path' if we decide to maintain key name but point to xlsx.
        # Let's check for 'zip_path' or 'filepath'.
        file_path = result.get('filepath') or result.get('zip_path')
        assert file_path is not None, "Export result should contain file path"
        
        # Determine if it's zip or xlsx (Test will fail here until we implement)
        if str(file_path).endswith('.zip'):
             pytest.fail("Service returned a ZIP file, expected .xlsx")
        
        assert str(file_path).endswith('.xlsx'), "Export should be an Excel file"
        assert os.path.exists(file_path), "Export file should exist on disk"

        # Verification with openpyxl
        wb = openpyxl.load_workbook(file_path)
        
        try:
            sheet_names = wb.sheetnames
            expected_sheets = ['Original Data', 'Cleansed Data', 'Deleted Jobs', 'Applied Rules', 'Summary']
            
            # Check if all expected sheets are present
            for sheet in expected_sheets:
                assert sheet in sheet_names, f"Sheet '{sheet}' missing from export"

            # 1. Verify Deleted Jobs Tab
            ws_deleted = wb['Deleted Jobs']
            deleted_ids = []
            
            # Plain string search in row values is safer if we don't know exact column order
            for row in ws_deleted.iter_rows(min_row=2, values_only=True):
                row_values = [str(cell) for cell in row if cell is not None]
                if "JOB_DEL_MANUAL" in row_values:
                    deleted_ids.append("JOB_DEL_MANUAL")
                if "JOB_DEL_RULE" in row_values:
                    deleted_ids.append("JOB_DEL_RULE")
                if "JOB_HL" in row_values:
                    deleted_ids.append("JOB_HL")
            
            assert "JOB_DEL_MANUAL" in deleted_ids, "Manually deleted job should be in 'Deleted Jobs'"
            assert "JOB_DEL_RULE" in deleted_ids, "Rule deleted job should be in 'Deleted Jobs'"
            assert "JOB_HL" not in deleted_ids, "Active job should not be in 'Deleted Jobs'"

            # 2. Verify Cleansed Data Tab
            ws_cleansed = wb['Cleansed Data']
            cleansed_ids = []
            headers = [cell.value for cell in ws_cleansed[1]]
            
            # Check for Highlight Reason column
            # It should be one of the first columns
            header_strs = [str(h) for h in headers if h]
            highlight_col_exists = "Highlight Reason" in header_strs or "Highlight_Reason" in header_strs
            assert highlight_col_exists, f"Cleansed Data headers missing 'Highlight Reason'. Found: {header_strs}"
            
            # Check rows for content
            for row in ws_cleansed.iter_rows(min_row=2, values_only=True):
                row_values = [str(cell) for cell in row if cell is not None]
                if "JOB_HL" in row_values:
                    cleansed_ids.append("JOB_HL")
                if "JOB_DEL_RULE" in row_values:
                    cleansed_ids.append("JOB_DEL_RULE")
                if "JOB_DEL_MANUAL" in row_values:
                    cleansed_ids.append("JOB_DEL_MANUAL")
            
            assert "JOB_HL" in cleansed_ids, "Cleansed job should be in 'Cleansed Data'"
            assert "JOB_DEL_RULE" not in cleansed_ids, "Deleted job (rule) should NOT be in 'Cleansed Data'"
            assert "JOB_DEL_MANUAL" not in cleansed_ids, "Deleted job (manual) should NOT be in 'Cleansed Data'"
            
            # Verify Highlight Reason content for JOB_HL
            # Find the row with JOB_HL
            hl_reason_idx = header_strs.index("Highlight Reason") if "Highlight Reason" in header_strs else header_strs.index("Highlight_Reason")
            
            found_reason = False
            for row in ws_cleansed.iter_rows(min_row=2, values_only=True):
                if "JOB_HL" in [str(c) for c in row]:
                     reason = row[hl_reason_idx]
                     if reason and "Review Subject" in str(reason):
                         found_reason = True
                         break
            assert found_reason, "Highlight reason should be populated for highlighted job"

        finally:
            wb.close()
            # Clean up the generated file
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except OSError:
                    # Ignore file removal errors during test cleanup (best-effort only)
                    pass
