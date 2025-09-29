from app.models import Order
from app.database import db
from datetime import datetime, timedelta
from math import ceil
from app.services import subcribe_tracking_numbers_for_alert, fetch_tracking_details

def subscribe_order_on_ups():
    chunk_size = 100
    two_days_ago = datetime.utcnow() - timedelta(days=20)
    orders = Order.query.filter(
        Order.ups_alert == False,
        Order.order_date >= two_days_ago,
        Order.tracking_number != None,
        Order.tracking_number != '',
        Order.parent_order_id.is_(None),
    ).all()
    tracking_numbers = [order.tracking_number for order in orders]
    num_chunks = ceil(len(tracking_numbers) / chunk_size)
    for i in range(num_chunks):
        chunk = tracking_numbers[i * chunk_size: (i + 1) * chunk_size]
        print(f"Processing batch {i + 1}/{num_chunks} with {len(chunk)} tracking numbers: {chunk}")
        subcribe_tracking_numbers_for_alert(chunk)
        for order in orders[i * chunk_size: (i + 1) * chunk_size]:
            order.ups_alert = True
            order.ups_alert_date = datetime.utcnow()
        db.session.commit()
        print(f"Batch {i + 1}/{num_chunks} - Marked {len(chunk)} orders as ups_alert = True")
    print("All batches processed and orders marked.")

def extract_tracking_timeline(inquiry_number):
    data = fetch_tracking_details(inquiry_number)
    timeline = []
    shipment = data.get('trackResponse', {}).get('shipment', [])
    if shipment:
        activity = shipment[0].get('package', [{}])[0].get('activity', [])
        for event in activity:
            date_str = event.get('date', '')
            time_str = event.get('time', '')
            description = event.get('status', {}).get('description', '')
            location = event.get('location', {}).get('address', {}).get('city', '') + ', ' + \
                       event.get('location', {}).get('address', {}).get('stateProvince', '')
            try:
                event_datetime = datetime.strptime(date_str + time_str, '%Y%m%d%H%M%S')
            except ValueError:
                event_datetime = None
            if event_datetime:
                timeline.append({
                    'datetime': event_datetime,
                    'description': description,
                    'location': location
                })
    timeline.sort(key=lambda x: x['datetime'])
    formatted_timeline = []
    for event in timeline:
        formatted_timeline.append({
            'date': event['datetime'].strftime('%m/%d/%Y'),
            'time': event['datetime'].strftime('%I:%M %p'),
            'description': event['description'],
            'location': event['location']
        })
    return formatted_timeline