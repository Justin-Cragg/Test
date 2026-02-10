import pandas as pd
import io
from django.db import transaction
from jobs.models import Job, ConciergeItem
from clients.models import Scheme, CorporateClient

class JobService:
    def import_data(self, file, client, data_type):
        """
        Imports data from a file (CSV/Excel) into the database.
        If client is None, it attempts to detect the client from the row data.
        
        Returns:
            Tuple of (count, errors, affected_clients, imported_items_by_client)
            where imported_items_by_client is a dict mapping client_id to list of item IDs
        """
        if file.name.endswith('.csv'):
            # ... (CSV reading logic remains same)
            # Read file content to bytes to avoid file pointer issues with different file types
            file.seek(0)
            content = file.read()
            
            # Try different encodings and separators
            encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
            df = None
            last_exception = None
            
            for encoding in encodings:
                try:
                    # Use BytesIO to ensure we have a clean stream for each attempt
                    byte_stream = io.BytesIO(content)
                    
                    # Try reading with default separator (comma)
                    try:
                        df = pd.read_csv(byte_stream, encoding=encoding)
                    except Exception as e:
                        # If comma fails, try tab
                        byte_stream.seek(0)
                        df = pd.read_csv(byte_stream, encoding=encoding, sep='\t')

                    # Check if it looks like it failed to parse columns (e.g. all in one column)
                    if len(df.columns) < 2:
                        byte_stream.seek(0)
                        try:
                            df_tab = pd.read_csv(byte_stream, encoding=encoding, sep='\t')
                            if len(df_tab.columns) > len(df.columns):
                                df = df_tab
                        except Exception as e:
                            pass
                    
                    # If we successfully read a dataframe with columns, break
                    if len(df.columns) > 1:
                        break
                except Exception as e:
                    last_exception = e
                    continue
            
            if df is None or len(df.columns) < 2:
                raise ValueError(f"Could not determine file encoding or format. Last error: {last_exception}")

        else:
            df = pd.read_excel(file)
        
        # Basic normalization
        df = df.fillna('')
        
        records_created = 0
        errors = []
        client_cache = {} # Cache for client lookups
        imported_items_by_client = {}  # Track imported item IDs per client
        
        with transaction.atomic():
            for _, row in df.iterrows():
                row_data = row.to_dict()
                
                current_client = client
                
                if data_type == 'job':
                    # Determine Client if not provided
                    if not current_client:
                        client_name = str(row_data.get('Member_Scheme_Group', '')).strip()
                        if not client_name:
                            errors.append(f"Row missing Member_Scheme_Group to identify client.")
                            continue
                        
                        if client_name in client_cache:
                            current_client = client_cache[client_name]
                        else:
                            current_client = CorporateClient.objects.filter(name__iexact=client_name).first()
                            if not current_client:
                                errors.append(f"Client '{client_name}' not found in database.")
                                continue
                            client_cache[client_name] = current_client

                    # Check for existing job to update or create new
                    job_id = str(row_data.get('Job_ID', ''))
                    if not job_id:
                        continue # Skip if no ID
                    
                    # Check for duplicates across clients
                    existing_job = Job.objects.filter(job_id=job_id).first()
                    if existing_job and existing_job.client != current_client:
                        errors.append(f"Job {job_id} already exists for client {existing_job.client.name}")
                        continue

                    # Handle Scheme creation
                    scheme_id = str(row_data.get('Member_Scheme_ID', '')).strip()
                    scheme_name = str(row_data.get('Member_Scheme_Name', '')).strip()
                    
                    if scheme_id:
                        # Check if scheme_id already exists for a different client
                        existing_scheme = Scheme.objects.filter(scheme_id=scheme_id).exclude(client=current_client).first()
                        if existing_scheme:
                            errors.append(f"Scheme ID '{scheme_id}' already exists for client '{existing_scheme.client.name}'. Cannot assign to client '{current_client.name}'.")
                            continue
                        
                        Scheme.objects.get_or_create(
                            client=current_client,
                            scheme_id=scheme_id,
                            defaults={'name': scheme_name}
                        )

                    job_defaults = {
                        'raw_data': row_data,
                        'is_cleansed': False,
                        'cleansing_log': [],
                        'member_scheme_id': scheme_id,
                        'member_scheme_name': scheme_name,
                    }
                    
                    # Map fields
                    job_mapping = {
                        'job_brief_date': 'Job_Brief_Date',
                        'job_close_date': 'Job_Close_Date',
                        'job_status': 'Job_Status',
                        'job_subject': 'Job_Subject',
                        'job_is_admin': 'Job_Is_Admin',
                        'job_master_job_id': 'Job_Master_Job_ID',
                        'job_main_linked': 'Job_Main_Linked',
                        'job_brief_method': 'Job_Brief_Method',
                        'job_bookable_research': 'Job_Bookable_Research',
                        'job_booking_status': 'Job_Booking_Status',
                        'job_booking_made': 'Job_Booking_Made',
                        'job_no_booking_reason': 'Job_No_Booking_Reason',
                        'job_billing_oss_olr_group': 'Job_Billing_OSS_OLR_Group',
                        'job_billing_oss_olr': 'Job_Billing_OSS_OLR',
                        'job_operational_oss_olr': 'Job_Operational_OSS_OLR',
                        'job_on_call_resolution': 'Job_On_Call_Resolution',
                        'job_dept': 'Job_Dept',
                        'job_group': 'Job_Group',
                        'job_type': 'Job_Type',
                        'job_location_country': 'Job_Location_Country',
                        'job_location_city': 'Job_Location_City',
                        'job_vendor_name': 'Job_Vendor_Name',
                        'job_vendor_id': 'Job_Vendor_ID',
                        'vendor_type': 'Vendor Type',
                        'job_est_booking_value': 'Job_Est_Booking_Value',
                        'job_booking_reference_no': 'Job_Booking_Reference_No',
                        'member_scheme_group': 'Member_Scheme_Group',
                        'member_group_name': 'Member_Group_Name',
                        'member_id': 'Member_ID',
                        'member_name': 'Member_Name',
                        'member_email': 'Member_Email',
                        'member_created_date': 'Member_Created_Date',
                        'member_gender': 'Member_Gender',
                        'member_country_of_residence': 'Member_Country_Of_Residence',
                        'member_language': 'Member_Language',
                        'member_primary_id': 'Member_Primary_ID',
                        'member_reference_1': 'Member_Reference_1',
                        'member_reference_2': 'Member_Reference_2',
                        'member_reference_3': 'Member_Reference_3',
                        'member_accounting_code': 'Member_Accounting_Code',
                        'allocated_employee_name': 'Allocated_Employee_Name',
                        'created_employee_name': 'Created_Employee_Name',
                        'created_employee_office': 'Created_Employee_Office',
                        'created_employee_subteam': 'Created_Employee_Subteam',
                        'created_employee_region': 'Created_Employee_Region',
                        'closed_employee_name': 'Closed_Employee_Name',
                        'closed_employee_office': 'Closed_Employee_Office',
                        'closed_employee_subteam': 'Closed_Employee_Subteam',
                        'closed_employee_region': 'Closed_Employee_Region',
                    }
                    
                    for model_field, csv_col in job_mapping.items():
                        if csv_col in row_data:
                            job_defaults[model_field] = str(row_data[csv_col])

                    Job.objects.update_or_create(
                        job_id=job_id,
                        defaults={**job_defaults, 'client': current_client}
                    )
                    records_created += 1
                    
                    # Track imported job IDs by client
                    if current_client.id not in imported_items_by_client:
                        imported_items_by_client[current_client.id] = []
                    imported_items_by_client[current_client.id].append(job_id)
                    
                elif data_type == 'concierge':
                    summary_id = str(row_data.get('SUMMARY ID', ''))
                    ci_id = str(row_data.get('CONCIERGE ITEM ID', ''))
                    task_id = str(row_data.get('TASK ID', ''))
                    
                    if not (summary_id and ci_id and task_id):
                        continue

                    # Determine Client if not provided
                    if not current_client:
                        client_name = str(row_data.get('SCHEME GROUPING', '')).strip()
                        if not client_name:
                            errors.append(f"Row missing SCHEME GROUPING to identify client.")
                            continue
                        
                        if client_name in client_cache:
                            current_client = client_cache[client_name]
                        else:
                            current_client = CorporateClient.objects.filter(name__iexact=client_name).first()
                            if not current_client:
                                errors.append(f"Client '{client_name}' not found in database.")
                                continue
                            client_cache[client_name] = current_client

                    # Check for duplicates across clients
                    existing_ci = ConciergeItem.objects.filter(
                        summary_id=summary_id,
                        concierge_item_id=ci_id,
                        task_id=task_id
                    ).first()
                    
                    if existing_ci and existing_ci.client != current_client:
                        errors.append(f"Concierge Item {summary_id}-{ci_id}-{task_id} already exists for client {existing_ci.client.name}")
                        continue

                    # Handle Scheme creation
                    scheme_id = str(row_data.get('SCHEME ID', '')).strip()
                    scheme_name = str(row_data.get('SCHEME NAME', '')).strip()
                    
                    if scheme_id:
                        # Check if scheme_id already exists for a different client
                        existing_scheme = Scheme.objects.filter(scheme_id=scheme_id).exclude(client=current_client).first()
                        if existing_scheme:
                            errors.append(f"Scheme ID '{scheme_id}' already exists for client '{existing_scheme.client.name}'. Cannot assign to client '{current_client.name}'.")
                            continue
                        
                        Scheme.objects.get_or_create(
                            client=current_client,
                            scheme_id=scheme_id,
                            defaults={'name': scheme_name}
                        )
                        
                    ci_defaults = {
                        'raw_data': row_data,
                        'is_cleansed': False,
                        'cleansing_log': [],
                        'scheme_id': scheme_id,
                        'scheme_name': scheme_name,
                        'scheme_grouping': str(row_data.get('SCHEME GROUPING', '')),
                    }
                    
                    concierge_mapping = {
                        'concierge_item_subject': 'CONCIERGE ITEM SUBJECT',
                        'concierge_item_status_name': 'CONCIERGE ITEM STATUS NAME',
                        'concierge_item_created_time_est': 'CONCIERGE ITEM CREATED TIME EST',
                        'concierge_item_closed_time_est': 'CONCIERGE ITEM CLOSED TIME EST',
                        'brief_method_name': 'BRIEF_METHOD_NAME',
                        'concierge_item_category': 'CONCIERGE ITEM CATEGORY',
                        'concierge_item_department': 'CONCIERGE ITEM DEPARTMENT',
                        'concierge_item_location_reference': 'CONCIERGE ITEM LOCATION REFERENCE',
                        'concierge_item_country_reference': 'CONCIERGE_ITEM_COUNTRY_REFERENCE',
                        'concierge_item_event_time': 'Day, Month, Year of CONCIERGE ITEM EVENT TIME',
                        'concierge_item_on_call_resolution': 'CONCIERGE ITEM ON CALL RESOLUTION',
                        'task_type_name': 'TASK TYPE NAME',
                        'task_subject': 'TASK SUBJECT',
                        'task_created_time_est': 'TASK CREATED TIME EST',
                        'task_closed_time_est': 'TASK CLOSED TIME EST',
                        'task_status_name': 'TASK STATUS NAME',
                        'budget': 'BUDGET',
                        'ci_task_order': 'CI TASK ORDER',
                        'is_billable': 'IS BILLABLE',
                        'is_proactive': 'IS PROACTIVE',
                        'alternatives': 'ALTERNATIVES',
                        'member_id': 'MEMBER ID',
                        'member_date_created': 'Day, Month, Year of MEMBER DATE CREATED',
                        'member_reference_1': 'MEMBER REFERENCE 1',
                        'member_reference_2': 'MEMBER REFERENCE 2',
                        'member_reference_3': 'MEMBER REFERENC _3',
                        'member_accounting_code': 'MEMBER ACCOUNTING CODE',
                        'scheme_region': 'SCHEME REGION',
                        'scheme_subregion': 'SCHEME SUBREGION',
                        'ci_created_employee_id': 'CI CREATED EMPLOYEE ID',
                        'ci_created_employee_name': 'CI CREATED EMPLOYEE NAME',
                        'ci_created_employee_region': 'CI CREATED EMPLOYEE REGION',
                        'ci_created_employee_subregion': 'CI CREATED EMPLOYEE SUBREGION',
                        'ci_created_employee_team': 'CI CREATED EMPLOYEE TEAM',
                        'ci_created_employee_subteam': 'CI CREATED EMPLOYEE SUBTEAM',
                        'ci_created_employee_manager': 'CI_CREATED_EMPLOYEE_MANAGER',
                        'ci_created_employee_office': 'CI CREATED EMPLOYEE OFFICE',
                        'ci_created_employee_finance_code': 'CI CREATED EMPLOYEE FINANCE CODE',
                        'ci_assigned_time_est': 'CI ASSIGNED TIME EST',
                        'ci_assigned_employee_id': 'CI ASSIGNED EMPLOYEE ID',
                        'ci_assigned_employee_name': 'CI ASSIGNED EMPLOYEE NAME',
                        'ci_assigned_employee_region': 'CI ASSIGNED EMPLOYEE REGION',
                        'ci_assigned_employee_subregion': 'CI ASSIGNED EMPLOYEE SUBREGION',
                        'ci_assigned_employee_team': 'CI ASSIGNED EMPLOYEE TEAM',
                        'ci_assigned_employee_subteam': 'CI ASSIGNED EMPLOYEE SUBTEAM',
                        'ci_assigned_employee_office': 'CI ASSIGNED EMPLOYEE OFFICE',
                        'ci_assigned_employee_finance_code': 'CI ASSIGNED EMPLOYEE FINANCE CODE',
                        'ci_closed_employee_id': 'CI CLOSED EMPLOYEE ID',
                        'ci_closed_employee_name': 'CI CLOSED EMPLOYEE NAME',
                        'ci_closed_employee_region': 'CI CLOSED EMPLOYEE REGION',
                        'ci_closed_employee_subregion': 'CI CLOSED EMPLOYEE SUBREGION',
                        'ci_closed_employee_team': 'CI CLOSED EMPLOYEE TEAM',
                        'ci_closed_employee_subteam': 'CI CLOSED EMPLOYEE SUBTEAM',
                        'ci_closed_employee_manager': 'CI_CLOSED_EMPLOYEE_MANAGER',
                        'ci_closed_employee_office': 'CI CLOSED EMPLOYEE OFFICE',
                        'ci_closed_employee_finance_code': 'CI CLOSED EMPLOYEE FINANCE CODE',
                        'member_requested_amendment': 'MEMBER_REQUESTED_AMENDMENT',
                        'rpin': 'RPIN',
                        'rpin_name': 'RPIN_NAME',
                    }
                    
                    for model_field, csv_col in concierge_mapping.items():
                        if csv_col in row_data:
                            ci_defaults[model_field] = str(row_data[csv_col])

                    ci_obj, created = ConciergeItem.objects.update_or_create(
                        summary_id=summary_id,
                        concierge_item_id=ci_id,
                        task_id=task_id,
                        defaults={**ci_defaults, 'client': current_client}
                    )
                    records_created += 1
                    
                    # Track imported concierge item IDs by client
                    if current_client.id not in imported_items_by_client:
                        imported_items_by_client[current_client.id] = []
                    imported_items_by_client[current_client.id].append(ci_obj.id)
        
        # Return affected clients for scheduled cleanse triggering
        affected_clients = set(client_cache.values())
        if client:
            affected_clients.add(client)
                    
        return records_created, errors, list(affected_clients), imported_items_by_client
