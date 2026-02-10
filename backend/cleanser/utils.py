"""
Utility functions for the cleanser module.
Provides date parsing and filtering utilities for period-based cleansing.
"""
from datetime import datetime, date
from typing import Optional, List, Tuple
import logging

logger = logging.getLogger(__name__)


def parse_item_date(date_str: Optional[str]) -> Optional[date]:
    """
    Parse a date string from various formats used in job/concierge data.
    
    Supported formats:
    - DD/MM/YYYY HH:MM:SS (Job brief date)
    - DD/MM/YYYY HH:MM (Concierge item created time)
    - DD/MM/YYYY (Date only)
    - YYYY-MM-DD (ISO format)
    - YYYY-MM-DD HH:MM:SS (ISO with time)
    - YYYY-MM-DDTHH:MM:SS (ISO 8601 with T separator)
    
    Args:
        date_str: The date string to parse
        
    Returns:
        A date object if parsing succeeds, None otherwise
    """
    if not date_str or not isinstance(date_str, str):
        return None
    
    date_str = date_str.strip()
    if not date_str:
        return None
    
    # List of formats to try, in order of likelihood
    formats = [
        "%d/%m/%Y %H:%M:%S",  # DD/MM/YYYY HH:MM:SS
        "%d/%m/%Y %H:%M",     # DD/MM/YYYY HH:MM
        "%d/%m/%Y",           # DD/MM/YYYY
        "%Y-%m-%dT%H:%M:%S",  # YYYY-MM-DDTHH:MM:SS (ISO 8601 with T)
        "%Y-%m-%dT%H:%M",     # YYYY-MM-DDTHH:MM (ISO 8601 with T, no seconds)
        "%Y-%m-%d %H:%M:%S",  # YYYY-MM-DD HH:MM:SS
        "%Y-%m-%d %H:%M",     # YYYY-MM-DD HH:MM
        "%Y-%m-%d",           # YYYY-MM-DD (ISO format)
        "%m/%d/%Y %H:%M:%S",  # MM/DD/YYYY HH:MM:SS (US format)
        "%m/%d/%Y %H:%M",     # MM/DD/YYYY HH:MM
        "%m/%d/%Y",           # MM/DD/YYYY
    ]
    
    for fmt in formats:
        try:
            parsed = datetime.strptime(date_str, fmt)
            return parsed.date()
        except ValueError:
            continue
    
    logger.warning(f"Could not parse date string: '{date_str}'")
    return None


def get_item_date_field(dataset_type: str) -> list:
    """
    Get the possible date field names for filtering based on dataset type.
    Returns multiple variations to handle case and format differences in data.
    
    Args:
        dataset_type: Either 'job' or 'concierge'
        
    Returns:
        List of possible field names to check (in priority order)
    """
    if dataset_type == 'concierge':
        return [
            'CONCIERGE ITEM CREATED TIME EST',  # Actual format in uploaded data
            'concierge_item_created_time_est',  # Normalized format
            'Concierge Item Created Time Est',  # Title case
        ]
    return [
        'Job_Brief_Date',      # Actual format in uploaded data
        'job_brief_date',      # Lowercase
        'JOB_BRIEF_DATE',      # Uppercase
        'Job Brief Date',      # With spaces
    ]


def get_date_from_item(item, dataset_type: str) -> Optional[str]:
    """
    Extract the date string from an item, trying multiple field name variations.
    
    Args:
        item: A Job or ConciergeItem object
        dataset_type: 'job' or 'concierge'
        
    Returns:
        The date string if found, None otherwise
    """
    field_names = get_item_date_field(dataset_type)
    
    if hasattr(item, 'raw_data') and item.raw_data:
        # Try each field name variation
        for field_name in field_names:
            date_str = item.raw_data.get(field_name)
            if date_str:
                return date_str
        
        # Fallback: case-insensitive search
        raw_data_lower = {k.lower().replace(' ', '_'): v for k, v in item.raw_data.items()}
        target_key = field_names[-1].lower().replace(' ', '_')  # Use normalized form
        if target_key in raw_data_lower:
            return raw_data_lower[target_key]
    
    # Try model attribute as last resort
    for field_name in field_names:
        attr_name = field_name.lower().replace(' ', '_')
        if hasattr(item, attr_name):
            return getattr(item, attr_name, None)
    
    return None


def is_date_in_range(
    item_date_str: Optional[str], 
    start_date: date, 
    end_date: date
) -> bool:
    """
    Check if an item's date falls within the specified range (inclusive).
    
    Args:
        item_date_str: The date string from the item
        start_date: The start of the range
        end_date: The end of the range
        
    Returns:
        True if the date is within range, False otherwise
    """
    item_date = parse_item_date(item_date_str)
    if item_date is None:
        return False
    return start_date <= item_date <= end_date


def filter_items_in_date_range(items, dataset_type: str, start_date: date, end_date: date):
    """
    Filter a queryset or list of items to only those within the date range.
    
    Args:
        items: QuerySet or list of Job/ConciergeItem objects
        dataset_type: 'job' or 'concierge'
        start_date: Start of the date range
        end_date: End of the date range
        
    Returns:
        List of items within the date range
    """
    filtered = []
    
    for item in items:
        date_str = get_date_from_item(item, dataset_type)
        
        if is_date_in_range(date_str, start_date, end_date):
            filtered.append(item)
    
    return filtered


def get_date_range_stats(items, dataset_type: str) -> dict:
    """
    Get statistics about items in a queryset grouped by date availability.
    
    Args:
        items: QuerySet or list of Job/ConciergeItem objects
        dataset_type: 'job' or 'concierge'
        
    Returns:
        Dictionary with counts of items with valid/invalid dates and date range
    """
    valid_dates = []
    invalid_count = 0
    
    for item in items:
        date_str = get_date_from_item(item, dataset_type)
        
        parsed = parse_item_date(date_str)
        if parsed:
            valid_dates.append(parsed)
        else:
            invalid_count += 1
    
    if valid_dates:
        return {
            'total': len(valid_dates) + invalid_count,
            'with_valid_date': len(valid_dates),
            'without_valid_date': invalid_count,
            'min_date': min(valid_dates).isoformat() if valid_dates else None,
            'max_date': max(valid_dates).isoformat() if valid_dates else None,
        }
    return {
        'total': invalid_count,
        'with_valid_date': 0,
        'without_valid_date': invalid_count,
        'min_date': None,
        'max_date': None,
    }


def check_committed_overlap(
    client_id: int,
    dataset_type: str,
    start_date: date,
    end_date: date
) -> Tuple[bool, List[dict]]:
    """
    Check if the given date range overlaps with any committed cleanse runs.
    
    Args:
        client_id: The client ID
        dataset_type: 'job' or 'concierge'
        start_date: Start of the proposed range
        end_date: End of the proposed range
        
    Returns:
        Tuple of (has_overlap, list of overlapping committed runs)
    """
    from .models import CleanseRun
    
    # Find committed runs that overlap with the given range
    # Overlap occurs when: existing_start <= end_date AND existing_end >= start_date
    overlapping_runs = CleanseRun.objects.filter(
        client_id=client_id,
        dataset_type=dataset_type,
        is_committed=True,
        start_date__lte=end_date,
        end_date__gte=start_date
    ).values('id', 'start_date', 'end_date', 'committed_at', 'stats')
    
    runs_list = list(overlapping_runs)
    return len(runs_list) > 0, runs_list


def get_items_excluding_committed(
    items,
    client_id: int,
    dataset_type: str,
    start_date: date,
    end_date: date
):
    """
    Filter items to exclude those that belong to committed cleanse runs
    within the overlapping period.
    
    Args:
        items: QuerySet or list of items
        client_id: The client ID
        dataset_type: 'job' or 'concierge'
        start_date: Start of the date range
        end_date: End of the date range
        
    Returns:
        List of items that are available for cleansing (not in committed runs)
    """
    from .models import CleanseRun
    
    # Get IDs of committed runs that overlap
    committed_run_ids = CleanseRun.objects.filter(
        client_id=client_id,
        dataset_type=dataset_type,
        is_committed=True,
        start_date__lte=end_date,
        end_date__gte=start_date
    ).values_list('id', flat=True)
    
    # Filter out items that belong to these committed runs
    available_items = []
    for item in items:
        if item.cleanse_run_id not in committed_run_ids:
            available_items.append(item)
    
    return available_items


def recompute_item_state_after_run_deletion(item, deleted_run_id: int) -> dict:
    """
    Recompute an item's cleansing state after a run is deleted.
    Removes log entries from the deleted run and recomputes the final state.
    
    Args:
        item: The Job or ConciergeItem instance
        deleted_run_id: The ID of the run being deleted
        
    Returns:
        Dictionary with the new state values to apply
    """
    # Filter out log entries from the deleted run
    new_log = [
        entry for entry in (item.cleansing_log or [])
        if entry.get('run_id') != deleted_run_id
    ]
    
    # If no log entries remain, reset to uncleansed state
    if not new_log:
        return {
            'cleansing_log': [],
            'cleansed_data': {},
            'is_cleansed': False,
            'is_deleted': False,
            'cleanse_run_id': None,
        }
    
    # Otherwise, we need to replay remaining actions to get final state
    # This is complex - for now, we'll keep the cleansed_data as is
    # but remove the association with the deleted run
    # and update is_deleted based on remaining log entries
    
    has_delete_action = any(
        entry.get('action_type') == 'delete' 
        for entry in new_log
    )
    
    # Find the most recent run_id from remaining entries
    remaining_run_ids = [entry.get('run_id') for entry in new_log if entry.get('run_id')]
    latest_run_id = remaining_run_ids[-1] if remaining_run_ids else None
    
    return {
        'cleansing_log': new_log,
        'is_deleted': has_delete_action,
        'cleanse_run_id': latest_run_id,
        # Keep cleansed_data as is - it reflects cumulative changes
    }


def get_scheme_field_names(dataset_type: str) -> List[str]:
    """
    Get the possible scheme ID field names based on dataset type.
    
    Args:
        dataset_type: Either 'job' or 'concierge'
        
    Returns:
        List of possible field names to check (in priority order)
    """
    if dataset_type == 'concierge':
        return [
            'SCHEME_ID',           # Uppercase format in uploaded data
            'scheme_id',           # Normalized format
            'Scheme_ID',           # Mixed case
            'Scheme ID',           # With space
        ]
    return [
        'Member_Scheme_ID',    # Actual format in uploaded data
        'MEMBER_SCHEME_ID',    # Uppercase
        'member_scheme_id',    # Lowercase normalized
        'Member Scheme ID',    # With spaces
    ]


def get_scheme_from_item(item, dataset_type: str) -> Optional[str]:
    """
    Extract the scheme ID from an item, trying multiple field name variations.
    
    Args:
        item: A Job or ConciergeItem object
        dataset_type: 'job' or 'concierge'
        
    Returns:
        The scheme ID string if found, None otherwise
    """
    field_names = get_scheme_field_names(dataset_type)
    
    if hasattr(item, 'raw_data') and item.raw_data:
        # Try each field name variation
        for field_name in field_names:
            scheme_id = item.raw_data.get(field_name)
            if scheme_id:
                return str(scheme_id).strip()
        
        # Fallback: case-insensitive search
        raw_data_lower = {k.lower().replace(' ', '_'): v for k, v in item.raw_data.items()}
        for field_name in field_names:
            target_key = field_name.lower().replace(' ', '_')
            if target_key in raw_data_lower:
                return str(raw_data_lower[target_key]).strip()
    
    # Try model attribute as last resort
    if dataset_type == 'concierge':
        if hasattr(item, 'scheme_id') and item.scheme_id:
            return str(item.scheme_id).strip()
    else:
        if hasattr(item, 'member_scheme_id') and item.member_scheme_id:
            return str(item.member_scheme_id).strip()
    
    return None


def get_scheme_name_from_item(item, dataset_type: str) -> Optional[str]:
    """
    Extract the scheme name from an item.
    
    Args:
        item: A Job or ConciergeItem object
        dataset_type: 'job' or 'concierge'
        
    Returns:
        The scheme name string if found, None otherwise
    """
    name_fields = []
    if dataset_type == 'concierge':
        name_fields = ['SCHEME_NAME', 'scheme_name', 'Scheme_Name', 'Scheme Name']
    else:
        name_fields = ['Member_Scheme_Name', 'MEMBER_SCHEME_NAME', 'member_scheme_name', 'Member Scheme Name']
    
    if hasattr(item, 'raw_data') and item.raw_data:
        for field_name in name_fields:
            name = item.raw_data.get(field_name)
            if name:
                return str(name).strip()
    
    # Try model attribute
    if dataset_type == 'concierge':
        if hasattr(item, 'scheme_name') and item.scheme_name:
            return str(item.scheme_name).strip()
    else:
        if hasattr(item, 'member_scheme_name') and item.member_scheme_name:
            return str(item.member_scheme_name).strip()
    
    return None


def filter_items_by_schemes(items: List, dataset_type: str, scheme_ids: List[str]) -> List:
    """
    Filter items to only those matching the specified scheme IDs.
    
    Args:
        items: List of Job/ConciergeItem objects
        dataset_type: 'job' or 'concierge'
        scheme_ids: List of scheme IDs to include
        
    Returns:
        List of items matching the scheme filter
    """
    if not scheme_ids:
        return items
    
    # Normalize scheme IDs for comparison
    normalized_scheme_ids = set(str(sid).strip().lower() for sid in scheme_ids)
    
    filtered = []
    for item in items:
        item_scheme = get_scheme_from_item(item, dataset_type)
        if item_scheme and item_scheme.lower() in normalized_scheme_ids:
            filtered.append(item)
    
    return filtered


def get_available_schemes(items: List, dataset_type: str) -> List[dict]:
    """
    Get unique schemes from a list of items with their counts.
    
    Args:
        items: List of Job/ConciergeItem objects
        dataset_type: 'job' or 'concierge'
        
    Returns:
        List of dicts with scheme_id, scheme_name, and count
    """
    scheme_counts = {}
    
    for item in items:
        scheme_id = get_scheme_from_item(item, dataset_type)
        if scheme_id:
            if scheme_id not in scheme_counts:
                scheme_name = get_scheme_name_from_item(item, dataset_type)
                scheme_counts[scheme_id] = {
                    'scheme_id': scheme_id,
                    'scheme_name': scheme_name or scheme_id,
                    'count': 0
                }
            scheme_counts[scheme_id]['count'] += 1
    
    # Sort by scheme name
    return sorted(
        scheme_counts.values(), 
        key=lambda x: (x['scheme_name'] or '').lower()
    )
