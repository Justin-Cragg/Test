from django.db import models
from clients.models import CorporateClient


class Job(models.Model):
    client = models.ForeignKey(CorporateClient, on_delete=models.CASCADE, related_name='jobs')
    # Mandatory Fields
    job_id = models.CharField(max_length=100, unique=True) # Unique ID
    member_scheme_id = models.CharField(max_length=100, blank=True, null=True)
    member_scheme_name = models.CharField(max_length=255, blank=True, null=True)
    member_scheme_group = models.CharField(max_length=255, blank=True, null=True)
    
    # Optional Fields (Subset of the large table, adding common ones, using TextField for potentially long content)
    job_brief_date = models.CharField(max_length=100, blank=True, null=True)
    job_close_date = models.CharField(max_length=100, blank=True, null=True)
    job_status = models.CharField(max_length=100, blank=True, null=True)
    job_subject = models.TextField(blank=True, null=True)
    job_is_admin = models.CharField(max_length=50, blank=True, null=True) # Boolean in CSV might be string
    job_master_job_id = models.CharField(max_length=100, blank=True, null=True)
    job_main_linked = models.CharField(max_length=100, blank=True, null=True)
    job_brief_method = models.CharField(max_length=100, blank=True, null=True)
    job_bookable_research = models.CharField(max_length=100, blank=True, null=True)
    job_booking_status = models.CharField(max_length=255, blank=True, null=True)
    job_booking_made = models.CharField(max_length=50, blank=True, null=True)
    job_no_booking_reason = models.CharField(max_length=255, blank=True, null=True)
    job_billing_oss_olr_group = models.CharField(max_length=100, blank=True, null=True)
    job_billing_oss_olr = models.CharField(max_length=100, blank=True, null=True)
    job_operational_oss_olr = models.CharField(max_length=100, blank=True, null=True)
    job_on_call_resolution = models.CharField(max_length=50, blank=True, null=True)
    job_dept = models.CharField(max_length=100, blank=True, null=True)
    job_group = models.CharField(max_length=100, blank=True, null=True)
    job_type = models.CharField(max_length=100, blank=True, null=True)
    job_location_country = models.CharField(max_length=100, blank=True, null=True)
    job_location_city = models.CharField(max_length=100, blank=True, null=True)
    job_vendor_name = models.CharField(max_length=255, blank=True, null=True)
    job_vendor_id = models.CharField(max_length=100, blank=True, null=True)
    vendor_type = models.CharField(max_length=100, blank=True, null=True)
    job_est_booking_value = models.CharField(max_length=100, blank=True, null=True)
    job_booking_reference_no = models.CharField(max_length=100, blank=True, null=True)
    member_group_name = models.CharField(max_length=100, blank=True, null=True)
    member_id = models.CharField(max_length=100, blank=True, null=True)
    member_name = models.CharField(max_length=255, blank=True, null=True)
    member_email = models.CharField(max_length=255, blank=True, null=True)
    member_created_date = models.CharField(max_length=100, blank=True, null=True)
    member_gender = models.CharField(max_length=50, blank=True, null=True)
    member_country_of_residence = models.CharField(max_length=100, blank=True, null=True)
    member_language = models.CharField(max_length=100, blank=True, null=True)
    member_primary_id = models.CharField(max_length=255, blank=True, null=True)
    member_reference_1 = models.CharField(max_length=255, blank=True, null=True)
    member_reference_2 = models.CharField(max_length=255, blank=True, null=True)
    member_reference_3 = models.CharField(max_length=255, blank=True, null=True)
    member_accounting_code = models.CharField(max_length=100, blank=True, null=True)
    allocated_employee_name = models.CharField(max_length=255, blank=True, null=True)
    created_employee_name = models.CharField(max_length=255, blank=True, null=True)
    created_employee_office = models.CharField(max_length=100, blank=True, null=True)
    created_employee_subteam = models.CharField(max_length=100, blank=True, null=True)
    created_employee_region = models.CharField(max_length=100, blank=True, null=True)
    closed_employee_name = models.CharField(max_length=255, blank=True, null=True)
    closed_employee_office = models.CharField(max_length=100, blank=True, null=True)
    closed_employee_subteam = models.CharField(max_length=100, blank=True, null=True)
    closed_employee_region = models.CharField(max_length=100, blank=True, null=True)

    # Cleansing Metadata
    raw_data = models.JSONField(default=dict) # Store original row data
    cleansed_data = models.JSONField(default=dict, blank=True) # Store cleansed row data
    is_cleansed = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False) # New field for review process
    is_deleted = models.BooleanField(default=False) # Mark as deleted instead of removing
    cleansing_log = models.JSONField(default=list) # List of changes applied with run_id tracking
    cleanse_run = models.ForeignKey(
        'cleanser.CleanseRun',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='jobs'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.job_id


class ConciergeItem(models.Model):
    client = models.ForeignKey(CorporateClient, on_delete=models.CASCADE, related_name='concierge_items')
    # Mandatory Fields
    summary_id = models.CharField(max_length=100)
    concierge_item_id = models.CharField(max_length=100)
    task_id = models.CharField(max_length=100)
    scheme_id = models.CharField(max_length=100, blank=True, null=True)
    scheme_name = models.CharField(max_length=255, blank=True, null=True)
    scheme_grouping = models.CharField(max_length=255, blank=True, null=True)

    # Optional Fields (Subset)
    concierge_item_subject = models.TextField(blank=True, null=True)
    concierge_item_status_name = models.CharField(max_length=100, blank=True, null=True)
    concierge_item_created_time_est = models.CharField(max_length=100, blank=True, null=True)
    concierge_item_closed_time_est = models.CharField(max_length=100, blank=True, null=True)
    brief_method_name = models.CharField(max_length=100, blank=True, null=True)
    concierge_item_category = models.CharField(max_length=100, blank=True, null=True)
    
    # New Fields
    concierge_item_department = models.CharField(max_length=100, blank=True, null=True)
    concierge_item_location_reference = models.CharField(max_length=255, blank=True, null=True)
    concierge_item_country_reference = models.CharField(max_length=100, blank=True, null=True)
    concierge_item_event_time = models.CharField(max_length=100, blank=True, null=True)
    concierge_item_on_call_resolution = models.CharField(max_length=50, blank=True, null=True)
    
    task_type_name = models.CharField(max_length=100, blank=True, null=True)
    task_subject = models.TextField(blank=True, null=True)
    task_created_time_est = models.CharField(max_length=100, blank=True, null=True)
    task_closed_time_est = models.CharField(max_length=100, blank=True, null=True)
    task_status_name = models.CharField(max_length=100, blank=True, null=True)
    budget = models.CharField(max_length=100, blank=True, null=True)
    ci_task_order = models.CharField(max_length=50, blank=True, null=True)
    is_billable = models.CharField(max_length=50, blank=True, null=True)
    is_proactive = models.CharField(max_length=50, blank=True, null=True)
    alternatives = models.CharField(max_length=50, blank=True, null=True)
    
    member_id = models.CharField(max_length=100, blank=True, null=True)
    member_date_created = models.CharField(max_length=100, blank=True, null=True)
    member_reference_1 = models.CharField(max_length=255, blank=True, null=True)
    member_reference_2 = models.CharField(max_length=255, blank=True, null=True)
    member_reference_3 = models.CharField(max_length=255, blank=True, null=True)
    member_accounting_code = models.CharField(max_length=100, blank=True, null=True)
    
    scheme_region = models.CharField(max_length=100, blank=True, null=True)
    scheme_subregion = models.CharField(max_length=100, blank=True, null=True)
    
    ci_created_employee_id = models.CharField(max_length=100, blank=True, null=True)
    ci_created_employee_name = models.CharField(max_length=255, blank=True, null=True)
    ci_created_employee_region = models.CharField(max_length=100, blank=True, null=True)
    ci_created_employee_subregion = models.CharField(max_length=100, blank=True, null=True)
    ci_created_employee_team = models.CharField(max_length=100, blank=True, null=True)
    ci_created_employee_subteam = models.CharField(max_length=100, blank=True, null=True)
    ci_created_employee_manager = models.CharField(max_length=255, blank=True, null=True)
    ci_created_employee_office = models.CharField(max_length=100, blank=True, null=True)
    ci_created_employee_finance_code = models.CharField(max_length=100, blank=True, null=True)
    
    ci_assigned_time_est = models.CharField(max_length=100, blank=True, null=True)
    ci_assigned_employee_id = models.CharField(max_length=100, blank=True, null=True)
    ci_assigned_employee_name = models.CharField(max_length=255, blank=True, null=True)
    ci_assigned_employee_region = models.CharField(max_length=100, blank=True, null=True)
    ci_assigned_employee_subregion = models.CharField(max_length=100, blank=True, null=True)
    ci_assigned_employee_team = models.CharField(max_length=100, blank=True, null=True)
    ci_assigned_employee_subteam = models.CharField(max_length=100, blank=True, null=True)
    ci_assigned_employee_office = models.CharField(max_length=100, blank=True, null=True)
    ci_assigned_employee_finance_code = models.CharField(max_length=100, blank=True, null=True)
    
    ci_closed_employee_id = models.CharField(max_length=100, blank=True, null=True)
    ci_closed_employee_name = models.CharField(max_length=255, blank=True, null=True)
    ci_closed_employee_region = models.CharField(max_length=100, blank=True, null=True)
    ci_closed_employee_subregion = models.CharField(max_length=100, blank=True, null=True)
    ci_closed_employee_team = models.CharField(max_length=100, blank=True, null=True)
    ci_closed_employee_subteam = models.CharField(max_length=100, blank=True, null=True)
    ci_closed_employee_manager = models.CharField(max_length=255, blank=True, null=True)
    ci_closed_employee_office = models.CharField(max_length=100, blank=True, null=True)
    ci_closed_employee_finance_code = models.CharField(max_length=100, blank=True, null=True)
    
    member_requested_amendment = models.CharField(max_length=255, blank=True, null=True)
    rpin = models.CharField(max_length=100, blank=True, null=True)
    rpin_name = models.CharField(max_length=255, blank=True, null=True)

    # Cleansing Metadata
    raw_data = models.JSONField(default=dict)
    cleansed_data = models.JSONField(default=dict, blank=True)
    is_cleansed = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False) # New field for review process
    is_deleted = models.BooleanField(default=False)
    cleansing_log = models.JSONField(default=list)  # List of changes applied with run_id tracking
    cleanse_run = models.ForeignKey(
        'cleanser.CleanseRun',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='concierge_items'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('summary_id', 'concierge_item_id', 'task_id')

    def __str__(self):
        return f"{self.summary_id}-{self.concierge_item_id}-{self.task_id}"
