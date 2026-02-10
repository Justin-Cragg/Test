"""
Utility functions for the Approvals module.
"""
from django.db.models import Q
from .models import ApprovalPeriod


def check_period_locked(client_id, dataset_type, start_date, end_date):
    """
    Check if a period is locked for a specific client and date range.
    
    Returns:
        tuple: (is_locked: bool, locked_period: ApprovalPeriod or None)
    """
    locked_period = ApprovalPeriod.objects.filter(
        client_id=client_id,
        start_date__lte=end_date,
        end_date__gte=start_date,
        status__in=['locked', 'submitted', 'approved']
    ).filter(
        Q(dataset_type=dataset_type) | Q(dataset_type='all')
    ).first()
    
    if locked_period:
        return True, locked_period
    return False, None


def commit_items_for_period(client_id, dataset_type, start_date, end_date):
    """
    Commit all items and cleanse runs for a locked period.
    
    Returns:
        dict: Statistics about what was committed
    """
    from jobs.models import Job, ConciergeItem
    from cleanser.models import CleanseRun
    from cleanser.utils import filter_items_in_date_range
    
    stats = {
        'items_committed': 0,
        'runs_committed': 0
    }
    
    # Commit items based on dataset type
    if dataset_type in ['job', 'all']:
        from clients.models import CorporateClient
        client = CorporateClient.objects.get(id=client_id)
        job_items = list(filter_items_in_date_range(
            Job.objects.filter(client=client, is_approved=False),
            'job', start_date, end_date
        ))
        for item in job_items:
            item.is_approved = True
            item.save(update_fields=['is_approved'])
        stats['items_committed'] += len(job_items)
    
    if dataset_type in ['concierge', 'all']:
        from clients.models import CorporateClient
        client = CorporateClient.objects.get(id=client_id)
        concierge_items = list(filter_items_in_date_range(
            ConciergeItem.objects.filter(client=client, is_approved=False),
            'concierge', start_date, end_date
        ))
        for item in concierge_items:
            item.is_approved = True
            item.save(update_fields=['is_approved'])
        stats['items_committed'] += len(concierge_items)
    
    # Commit cleanse runs
    runs_filter = CleanseRun.objects.filter(
        client_id=client_id,
        is_committed=False,
        start_date__lte=end_date,
        end_date__gte=start_date
    )
    
    if dataset_type != 'all':
        runs_filter = runs_filter.filter(dataset_type=dataset_type)
    
    stats['runs_committed'] = runs_filter.update(is_committed=True)
    
    return stats
