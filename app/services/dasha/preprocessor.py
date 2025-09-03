from datetime import datetime, date, timedelta
from dateutil.parser import parse
from typing import List, Dict, Any, Optional

def slice_dasha_window(dasha_data: List[Dict], reference_date: date, months_ahead: int = 6, months_back: int = 1) -> List[Dict]:
    """
    Slice dasha data to return periods within a time window around the reference date.
    
    FIXED: Now includes periods that OVERLAP with the time window, not just periods that START within it.
    This means currently active periods are included even if they started years ago.
    
    Args:
        dasha_data: List of dasha periods with 'start' and 'end' fields
        reference_date: Reference date (usually today)
        months_ahead: How many months ahead to include
        months_back: How many months back to include
    
    Returns:
        List of dasha periods within the time window
    """
    if not dasha_data:
        return []
    
    # Convert date to datetime for comparison if needed
    if isinstance(reference_date, date) and not isinstance(reference_date, datetime):
        reference_datetime = datetime.combine(reference_date, datetime.min.time())
    else:
        reference_datetime = reference_date
    
    # Calculate time window
    from_date = reference_datetime - timedelta(days=30 * months_back)
    to_date = reference_datetime + timedelta(days=30 * months_ahead)
    
    print(f"DEBUG: Filtering dashas for time window {from_date.date()} to {to_date.date()}")
    
    # Filter dasha periods within the time window
    filtered_dashas = []
    for entry in dasha_data:
        start_field = entry.get('start') or entry.get('start_date')
        end_field = entry.get('end') or entry.get('end_date')
        
        if not start_field or not end_field:
            continue
        
        try:
            entry_start = parse(start_field)
            entry_end = parse(end_field)
            
            # Check if period OVERLAPS with time window (not just starts within it)
            period_overlaps = (entry_start <= to_date) and (entry_end >= from_date)
            
            status = "INCLUDED" if period_overlaps else "EXCLUDED"
            print(f"DEBUG: Period {entry.get('planet', 'Unknown')}: {entry_start.date()} to {entry_end.date()} - {status}")
            
            if period_overlaps:
                filtered_dashas.append(entry)
        except (ValueError, TypeError):
            # Skip entries with invalid date formats
            continue
    
    print(f"DEBUG: Filtered {len(filtered_dashas)} dashas from {len(dasha_data)} total")
    return filtered_dashas

def summarize_dasha_period(dasha_period: Dict[str, Any]) -> Dict[str, Any]:
    """
    Summarize a dasha period by extracting key information and formatting it for display.
    
    Args:
        dasha_period: Dictionary containing dasha period data
    
    Returns:
        Dictionary with summarized dasha information
    """
    if not isinstance(dasha_period, dict):
        return {}
    
    # Extract basic information
    planet = dasha_period.get('planet', 'Unknown')
    start_date = dasha_period.get('start_date') or dasha_period.get('start')
    end_date = dasha_period.get('end_date') or dasha_period.get('end')
    duration_years = dasha_period.get('duration_years', 0)
    
    # Create summary
    summary = {
        'planet': planet,
        'start_date': start_date,
        'end_date': end_date,
        'duration_years': duration_years,
        'type': 'mahadasha'  # Default to mahadasha for top-level periods
    }
    
    # Add sub-periods if available
    if 'antardashas' in dasha_period and dasha_period['antardashas']:
        summary['sub_periods_count'] = len(dasha_period['antardashas'])
        summary['has_sub_periods'] = True
        
        # Extract current/active sub-period if within date range
        current_date = datetime.now()
        active_sub_period = None
        
        for antardasha in dasha_period['antardashas']:
            if not isinstance(antardasha, dict):
                continue
                
            sub_start = antardasha.get('start_date')
            sub_end = antardasha.get('end_date')
            
            if sub_start and sub_end:
                try:
                    sub_start_dt = parse(sub_start)
                    sub_end_dt = parse(sub_end)
                    
                    if sub_start_dt <= current_date <= sub_end_dt:
                        active_sub_period = {
                            'planet': antardasha.get('planet', 'Unknown'),
                            'start_date': sub_start,
                            'end_date': sub_end,
                            'type': 'antardasha'
                        }
                        break
                except (ValueError, TypeError):
                    continue
        
        if active_sub_period:
            summary['active_sub_period'] = active_sub_period
    else:
        summary['has_sub_periods'] = False
        summary['sub_periods_count'] = 0
    
    # Calculate remaining duration
    if start_date and end_date:
        try:
            start_dt = parse(start_date)
            end_dt = parse(end_date)
            current_dt = datetime.now()
            
            if current_dt < start_dt:
                summary['status'] = 'upcoming'
                summary['time_until_start'] = (start_dt - current_dt).days
            elif current_dt > end_dt:
                summary['status'] = 'completed'
                summary['time_since_end'] = (current_dt - end_dt).days
            else:
                summary['status'] = 'active'
                summary['time_remaining'] = (end_dt - current_dt).days
                summary['progress_percentage'] = round(
                    ((current_dt - start_dt).total_seconds() / (end_dt - start_dt).total_seconds()) * 100, 2
                )
        except (ValueError, TypeError):
            summary['status'] = 'unknown'
    
    return summary

def get_current_dasha_period(dasha_data: List[Dict], reference_date: Optional[date] = None) -> Optional[Dict]:
    """
    Get the currently active dasha period for a given reference date.
    
    Args:
        dasha_data: List of dasha periods
        reference_date: Date to check for active period (defaults to today)
    
    Returns:
        Currently active dasha period or None if not found
    """
    if not dasha_data:
        return None
    
    if reference_date is None:
        reference_date = date.today()
    
    reference_datetime = datetime.combine(reference_date, datetime.min.time())
    
    for period in dasha_data:
        if not isinstance(period, dict):
            continue
            
        start_field = period.get('start_date') or period.get('start')
        end_field = period.get('end_date') or period.get('end')
        
        if not start_field or not end_field:
            continue
            
        try:
            start_dt = parse(start_field)
            end_dt = parse(end_field)
            
            if start_dt <= reference_datetime <= end_dt:
                return period
        except (ValueError, TypeError):
            continue
    
    return None

def format_dasha_for_display(dasha_summary: Dict[str, Any]) -> str:
    """
    Format a dasha summary for human-readable display.
    
    Args:
        dasha_summary: Dictionary containing summarized dasha information
    
    Returns:
        Formatted string for display
    """
    if not isinstance(dasha_summary, dict):
        return "Invalid dasha data"
    
    planet = dasha_summary.get('planet', 'Unknown')
    status = dasha_summary.get('status', 'unknown')
    duration_years = dasha_summary.get('duration_years', 0)
    
    display_parts = [f"{planet} Mahadasha ({duration_years} years)"]
    
    if status == 'active':
        time_remaining = dasha_summary.get('time_remaining', 0)
        progress = dasha_summary.get('progress_percentage', 0)
        display_parts.append(f"Active - {time_remaining} days remaining ({progress}% complete)")
        
        if dasha_summary.get('active_sub_period'):
            sub_period = dasha_summary['active_sub_period']
            display_parts.append(f"Current Antardasha: {sub_period['planet']}")
    
    elif status == 'upcoming':
        time_until = dasha_summary.get('time_until_start', 0)
        display_parts.append(f"Upcoming - starts in {time_until} days")
    
    elif status == 'completed':
        time_since = dasha_summary.get('time_since_end', 0)
        display_parts.append(f"Completed - ended {time_since} days ago")
    
    return " | ".join(display_parts)
