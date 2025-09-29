from app import db
from app.models import User, ClientRecord, Document

def find_user(user_name=None, email=None):
    user_by_user_name = User.query.filter_by(user_name=user_name).first()
    user_by_email = User.query.filter_by(email=email).first()
    return (user_by_user_name or user_by_email)

def update_client_id_status():
    try:
        resource_ids = Document.query.with_entities(Document.resource_id).distinct().all()
        unique_client_ids = [row[0] for row in resource_ids if row[0] is not None]  # Extract IDs
        ClientRecord.query.filter(
            ClientRecord.id.in_(unique_client_ids),
        ).update(
            {ClientRecord.id_uploaded: True, ClientRecord.id_verification_reminder_sent_at: None},
            synchronize_session=False
        )
        db.session.commit()
        print(f"Updated {len(unique_client_ids)} clients to id_uploaded=True")
    except Exception as e:
        db.session.rollback()
        print(f"Error updating client ID statuses: {str(e)}")
