from datetime import datetime
import pytz

TIME_ZONE_MAP = {
    # USA and Canada Time Zones
    'PST': 'US/Pacific',
    'PDT': 'US/Pacific',
    'MST': 'US/Mountain',
    'MDT': 'US/Mountain',
    'CST': 'US/Central',
    'CDT': 'US/Central',
    'EST': 'US/Eastern',
    'EDT': 'US/Eastern',
    'AST': 'Canada/Atlantic',
    'ADT': 'Canada/Atlantic',
    'NST': 'Canada/Newfoundland',
    'NDT': 'Canada/Newfoundland',

    # United Kingdom Time Zones
    'GMT': 'Europe/London',
    'BST': 'Europe/London',

    # Australian Time Zones
    'AEST': 'Australia/Sydney',
    'AEDT': 'Australia/Sydney',
    'ACST': 'Australia/Adelaide',
    'ACDT': 'Australia/Adelaide',
    'AWST': 'Australia/Perth',

    # Add other time zones as needed...
}

def parse_order_datetime(order_data):
    date_str = order_data.get('DATE OF ORDER')
    time_str = order_data.get('TIME OF ORDER')
    if not time_str:
        time_str = '12:00AM'  # Default to midnight if no time is provided

    time_str = time_str.upper().strip()
    if " " in time_str:
        time_part, timezone_abbr = time_str.rsplit(' ', 1)
    else:
        time_part = time_str
        timezone_abbr = ''
    date_time_str = f"{date_str} {time_part}"
    format_str = "%m/%d/%Y %I:%M%p"
    try:
        naive_datetime = datetime.strptime(date_time_str, format_str)
    except ValueError:
        print(f"Error parsing date and time: {date_time_str}")
        return None

    if timezone_abbr in TIME_ZONE_MAP:
        timezone = pytz.timezone(TIME_ZONE_MAP[timezone_abbr])
        localized_datetime = timezone.localize(naive_datetime)
    else:
        localized_datetime = pytz.utc.localize(naive_datetime)
    return localized_datetime

def date_formatter_for_pb(date_str):
    if not date_str:
        return ''

    if '.' in date_str:
        fraction_part = date_str.split('.')[1].rstrip('Z')
        if fraction_part:
            return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%S.%fZ")
    else:
        return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%SZ")