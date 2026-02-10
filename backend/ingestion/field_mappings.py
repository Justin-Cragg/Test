"""
Field mappings for Snowflake to Django model transformations.

Provides explicit mapping configurations for Jobs and Concierge Items,
including data types, required fields, and default values.
"""
from dataclasses import dataclass
from typing import Any, Callable, Optional


@dataclass
class FieldMapping:
    """Definition of a single field mapping."""
    source_column: str  # Snowflake column name
    destination_field: str  # Django model field name
    required: bool = False
    default: Any = ''
    transformer: Optional[Callable[[Any], Any]] = None  # Optional transformation function


def str_transform(value: Any) -> str:
    """Transform value to string, handling None."""
    if value is None:
        return ''
    return str(value).strip()


def bool_transform(value: Any) -> str:
    """Transform value to boolean string for CharField storage."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'True' if value else 'False'
    str_val = str(value).strip().lower()
    if str_val in ('true', '1', 'yes', 'y'):
        return 'True'
    elif str_val in ('false', '0', 'no', 'n'):
        return 'False'
    return str_val


# =============================================================================
# Jobs Field Mapping
# Source: TDWT.TENDATAWAREHOUSE_INTERNAL.TAB_V1_JOB_OPS
# Destination: jobs.models.Job
# =============================================================================

JOB_FIELD_MAPPINGS = [
    # Primary Key / Identifier
    FieldMapping('JOB_ID', 'job_id', required=True),
    
    # Scheme Information
    FieldMapping('MEMBER_SCHEME_ID', 'member_scheme_id', transformer=str_transform),
    FieldMapping('MEMBER_SCHEME_NAME', 'member_scheme_name', transformer=str_transform),
    FieldMapping('MEMBER_SCHEME_GROUP', 'member_scheme_group', transformer=str_transform),
    
    # Job Details
    FieldMapping('JOB_BRIEF_DATE', 'job_brief_date', transformer=str_transform),
    FieldMapping('JOB_CLOSE_DATE', 'job_close_date', transformer=str_transform),
    FieldMapping('JOB_STATUS', 'job_status', transformer=str_transform),
    FieldMapping('JOB_SUBJECT', 'job_subject', transformer=str_transform),
    FieldMapping('JOB_IS_ADMIN', 'job_is_admin', transformer=bool_transform),
    FieldMapping('JOB_MASTER_JOB_ID', 'job_master_job_id', transformer=str_transform),
    FieldMapping('JOB_MAIN_LINKED', 'job_main_linked', transformer=str_transform),
    FieldMapping('JOB_BRIEF_METHOD', 'job_brief_method', transformer=str_transform),
    FieldMapping('JOB_BOOKABLE_RESEARCH', 'job_bookable_research', transformer=str_transform),
    FieldMapping('JOB_BOOKING_STATUS', 'job_booking_status', transformer=str_transform),
    FieldMapping('JOB_BOOKING_MADE', 'job_booking_made', transformer=bool_transform),
    FieldMapping('JOB_NO_BOOKING_REASON', 'job_no_booking_reason', transformer=str_transform),
    FieldMapping('JOB_BILLING_OSS_OLR_GROUP', 'job_billing_oss_olr_group', transformer=str_transform),
    FieldMapping('JOB_BILLING_OSS_OLR', 'job_billing_oss_olr', transformer=str_transform),
    FieldMapping('JOB_OPERATIONAL_OSS_OLR', 'job_operational_oss_olr', transformer=str_transform),
    FieldMapping('JOB_ON_CALL_RESOLUTION', 'job_on_call_resolution', transformer=bool_transform),
    FieldMapping('JOB_DEPT', 'job_dept', transformer=str_transform),
    FieldMapping('JOB_GROUP', 'job_group', transformer=str_transform),
    FieldMapping('JOB_TYPE', 'job_type', transformer=str_transform),
    FieldMapping('JOB_LOCATION_COUNTRY', 'job_location_country', transformer=str_transform),
    FieldMapping('JOB_LOCATION_CITY', 'job_location_city', transformer=str_transform),
    FieldMapping('JOB_VENDOR_NAME', 'job_vendor_name', transformer=str_transform),
    FieldMapping('JOB_VENDOR_ID', 'job_vendor_id', transformer=str_transform),
    FieldMapping('VENDOR_TYPE', 'vendor_type', transformer=str_transform),
    FieldMapping('JOB_EST_BOOKING_VALUE', 'job_est_booking_value', transformer=str_transform),
    FieldMapping('JOB_BOOKING_REFERENCE_NO', 'job_booking_reference_no', transformer=str_transform),
    
    # Member Information
    FieldMapping('MEMBER_GROUP_NAME', 'member_group_name', transformer=str_transform),
    FieldMapping('MEMBER_ID', 'member_id', transformer=str_transform),
    FieldMapping('MEMBER_NAME', 'member_name', transformer=str_transform),
    FieldMapping('MEMBER_EMAIL', 'member_email', transformer=str_transform),
    FieldMapping('MEMBER_CREATED_DATE', 'member_created_date', transformer=str_transform),
    FieldMapping('MEMBER_GENDER', 'member_gender', transformer=str_transform),
    FieldMapping('MEMBER_COUNTRY_OF_RESIDENCE', 'member_country_of_residence', transformer=str_transform),
    FieldMapping('MEMBER_LANGUAGE', 'member_language', transformer=str_transform),
    FieldMapping('MEMBER_PRIMARY_ID', 'member_primary_id', transformer=str_transform),
    FieldMapping('MEMBER_REFERENCE_1', 'member_reference_1', transformer=str_transform),
    FieldMapping('MEMBER_REFERENCE_2', 'member_reference_2', transformer=str_transform),
    FieldMapping('MEMBER_REFERENCE_3', 'member_reference_3', transformer=str_transform),
    FieldMapping('MEMBER_ACCOUNTING_CODE', 'member_accounting_code', transformer=str_transform),
    
    # Employee Information
    FieldMapping('ALLOCATED_EMPLOYEE_NAME', 'allocated_employee_name', transformer=str_transform),
    FieldMapping('CREATED_EMPLOYEE_NAME', 'created_employee_name', transformer=str_transform),
    FieldMapping('CREATED_EMPLOYEE_OFFICE', 'created_employee_office', transformer=str_transform),
    FieldMapping('CREATED_EMPLOYEE_SUBTEAM', 'created_employee_subteam', transformer=str_transform),
    FieldMapping('CREATED_EMPLOYEE_REGION', 'created_employee_region', transformer=str_transform),
    FieldMapping('CLOSED_EMPLOYEE_NAME', 'closed_employee_name', transformer=str_transform),
    FieldMapping('CLOSED_EMPLOYEE_OFFICE', 'closed_employee_office', transformer=str_transform),
    FieldMapping('CLOSED_EMPLOYEE_SUBTEAM', 'closed_employee_subteam', transformer=str_transform),
    FieldMapping('CLOSED_EMPLOYEE_REGION', 'closed_employee_region', transformer=str_transform),
]


# =============================================================================
# Concierge Items Field Mapping
# Source: TDWT.TENDATAWAREHOUSE_INTERNAL.CORPORATE_CONCIERGE_ITEM_REPORT
# Destination: jobs.models.ConciergeItem
# =============================================================================

CONCIERGE_FIELD_MAPPINGS = [
    # Primary Keys / Identifiers (composite key)
    FieldMapping('SUMMARY_ID', 'summary_id', required=True),
    FieldMapping('CONCIERGE_ITEM_ID', 'concierge_item_id', required=True),
    FieldMapping('TASK_ID', 'task_id', required=True),
    
    # Scheme Information
    FieldMapping('SCHEME_ID', 'scheme_id', transformer=str_transform),
    FieldMapping('SCHEME_NAME', 'scheme_name', transformer=str_transform),
    FieldMapping('SCHEME_GROUPING', 'scheme_grouping', transformer=str_transform),
    
    # Concierge Item Details
    FieldMapping('CONCIERGE_ITEM_SUBJECT', 'concierge_item_subject', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_STATUS_NAME', 'concierge_item_status_name', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_CREATED_TIME_EST', 'concierge_item_created_time_est', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_CLOSED_TIME_EST', 'concierge_item_closed_time_est', transformer=str_transform),
    FieldMapping('BRIEF_METHOD_NAME', 'brief_method_name', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_CATEGORY', 'concierge_item_category', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_DEPARTMENT', 'concierge_item_department', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_LOCATION_REFERENCE', 'concierge_item_location_reference', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_COUNTRY_REFERENCE', 'concierge_item_country_reference', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_EVENT_TIME', 'concierge_item_event_time', transformer=str_transform),
    FieldMapping('CONCIERGE_ITEM_ON_CALL_RESOLUTION', 'concierge_item_on_call_resolution', transformer=bool_transform),
    
    # Task Details
    FieldMapping('TASK_TYPE_NAME', 'task_type_name', transformer=str_transform),
    FieldMapping('TASK_SUBJECT', 'task_subject', transformer=str_transform),
    FieldMapping('TASK_CREATED_TIME_EST', 'task_created_time_est', transformer=str_transform),
    FieldMapping('TASK_CLOSED_TIME_EST', 'task_closed_time_est', transformer=str_transform),
    FieldMapping('TASK_STATUS_NAME', 'task_status_name', transformer=str_transform),
    FieldMapping('BUDGET', 'budget', transformer=str_transform),
    FieldMapping('CI_TASK_ORDER', 'ci_task_order', transformer=str_transform),
    FieldMapping('IS_BILLABLE', 'is_billable', transformer=bool_transform),
    FieldMapping('IS_PROACTIVE', 'is_proactive', transformer=bool_transform),
    FieldMapping('ALTERNATIVES', 'alternatives', transformer=str_transform),
    
    # Member Information
    FieldMapping('MEMBER_ID', 'member_id', transformer=str_transform),
    FieldMapping('MEMBER_DATE_CREATED', 'member_date_created', transformer=str_transform),
    FieldMapping('MEMBER_REFERENCE_1', 'member_reference_1', transformer=str_transform),
    FieldMapping('MEMBER_REFERENCE_2', 'member_reference_2', transformer=str_transform),
    FieldMapping('MEMBER_REFERENCE_3', 'member_reference_3', transformer=str_transform),
    FieldMapping('MEMBER_ACCOUNTING_CODE', 'member_accounting_code', transformer=str_transform),
    
    # Scheme Region
    FieldMapping('SCHEME_REGION', 'scheme_region', transformer=str_transform),
    FieldMapping('SCHEME_SUBREGION', 'scheme_subregion', transformer=str_transform),
    
    # Created Employee
    FieldMapping('CI_CREATED_EMPLOYEE_ID', 'ci_created_employee_id', transformer=str_transform),
    FieldMapping('CI_CREATED_EMPLOYEE_NAME', 'ci_created_employee_name', transformer=str_transform),
    FieldMapping('CI_CREATED_EMPLOYEE_REGION', 'ci_created_employee_region', transformer=str_transform),
    FieldMapping('CI_CREATED_EMPLOYEE_SUBREGION', 'ci_created_employee_subregion', transformer=str_transform),
    FieldMapping('CI_CREATED_EMPLOYEE_TEAM', 'ci_created_employee_team', transformer=str_transform),
    FieldMapping('CI_CREATED_EMPLOYEE_SUBTEAM', 'ci_created_employee_subteam', transformer=str_transform),
    FieldMapping('CI_CREATED_EMPLOYEE_MANAGER', 'ci_created_employee_manager', transformer=str_transform),
    FieldMapping('CI_CREATED_EMPLOYEE_OFFICE', 'ci_created_employee_office', transformer=str_transform),
    FieldMapping('CI_CREATED_EMPLOYEE_FINANCE_CODE', 'ci_created_employee_finance_code', transformer=str_transform),
    
    # Assigned Employee
    FieldMapping('CI_ASSIGNED_TIME_EST', 'ci_assigned_time_est', transformer=str_transform),
    FieldMapping('CI_ASSIGNED_EMPLOYEE_ID', 'ci_assigned_employee_id', transformer=str_transform),
    FieldMapping('CI_ASSIGNED_EMPLOYEE_NAME', 'ci_assigned_employee_name', transformer=str_transform),
    FieldMapping('CI_ASSIGNED_EMPLOYEE_REGION', 'ci_assigned_employee_region', transformer=str_transform),
    FieldMapping('CI_ASSIGNED_EMPLOYEE_SUBREGION', 'ci_assigned_employee_subregion', transformer=str_transform),
    FieldMapping('CI_ASSIGNED_EMPLOYEE_TEAM', 'ci_assigned_employee_team', transformer=str_transform),
    FieldMapping('CI_ASSIGNED_EMPLOYEE_SUBTEAM', 'ci_assigned_employee_subteam', transformer=str_transform),
    FieldMapping('CI_ASSIGNED_EMPLOYEE_OFFICE', 'ci_assigned_employee_office', transformer=str_transform),
    FieldMapping('CI_ASSIGNED_EMPLOYEE_FINANCE_CODE', 'ci_assigned_employee_finance_code', transformer=str_transform),
    
    # Closed Employee
    FieldMapping('CI_CLOSED_EMPLOYEE_ID', 'ci_closed_employee_id', transformer=str_transform),
    FieldMapping('CI_CLOSED_EMPLOYEE_NAME', 'ci_closed_employee_name', transformer=str_transform),
    FieldMapping('CI_CLOSED_EMPLOYEE_REGION', 'ci_closed_employee_region', transformer=str_transform),
    FieldMapping('CI_CLOSED_EMPLOYEE_SUBREGION', 'ci_closed_employee_subregion', transformer=str_transform),
    FieldMapping('CI_CLOSED_EMPLOYEE_TEAM', 'ci_closed_employee_team', transformer=str_transform),
    FieldMapping('CI_CLOSED_EMPLOYEE_SUBTEAM', 'ci_closed_employee_subteam', transformer=str_transform),
    FieldMapping('CI_CLOSED_EMPLOYEE_MANAGER', 'ci_closed_employee_manager', transformer=str_transform),
    FieldMapping('CI_CLOSED_EMPLOYEE_OFFICE', 'ci_closed_employee_office', transformer=str_transform),
    FieldMapping('CI_CLOSED_EMPLOYEE_FINANCE_CODE', 'ci_closed_employee_finance_code', transformer=str_transform),
    
    # Other
    FieldMapping('MEMBER_REQUESTED_AMENDMENT', 'member_requested_amendment', transformer=str_transform),
    FieldMapping('RPIN', 'rpin', transformer=str_transform),
    FieldMapping('RPIN_NAME', 'rpin_name', transformer=str_transform),
]


def get_job_mappings() -> list[FieldMapping]:
    """Get the job field mappings."""
    return JOB_FIELD_MAPPINGS


def get_concierge_mappings() -> list[FieldMapping]:
    """Get the concierge item field mappings."""
    return CONCIERGE_FIELD_MAPPINGS


def transform_row(row: dict, mappings: list[FieldMapping]) -> dict:
    """
    Transform a source row using the field mappings.
    
    Args:
        row: Source row dictionary from Snowflake
        mappings: List of field mappings to apply
        
    Returns:
        Transformed dictionary with destination field names
    """
    result = {}
    
    for mapping in mappings:
        source_value = row.get(mapping.source_column)
        
        if source_value is None:
            if mapping.required:
                raise ValueError(f"Required field {mapping.source_column} is missing")
            value = mapping.default
        else:
            value = source_value
        
        # Apply transformer if present
        if mapping.transformer:
            value = mapping.transformer(value)
        
        result[mapping.destination_field] = value
    
    return result


def get_required_fields(mappings: list[FieldMapping]) -> list[str]:
    """Get list of required source column names."""
    return [m.source_column for m in mappings if m.required]
