from datetime import datetime, timedelta
from app.models import PbInvoice
from app.services import check_if_invoice_is_unpaid_on_pb, delete_client_invoice
from config import Config

def delete_old_unpaid_invoices():
    """
    Find and delete unpaid invoices older than 60 days.
    """
    sixty_days_ago = datetime.utcnow() - timedelta(days=60)

    old_invoices = PbInvoice.query.filter(
        PbInvoice.date_created < sixty_days_ago,
        PbInvoice.status == "unpaid"
    ).order_by(
        PbInvoice.date_created.desc()
    ).all()

    if not old_invoices:
        print("✅ No unpaid invoices older than 60 days.")
        return

    print(f"🔍 Found {len(old_invoices)} old unpaid invoice(s). Processing...")

    for invoice in old_invoices:
        safely_delete_invoice(invoice)


def safely_delete_invoice(invoice: PbInvoice) -> bool:
    """
    Safely delete a PB invoice if it's still unpaid.

    Returns True if deleted and status updated in DB.
    Returns False if deletion was skipped or failed.
    """
    if not Config.is_production():
        print("🚫 Skipped: Invoice deletion only allowed in production.")
        return False

    try:
        if not invoice.pb_invoice_id:
            print(f"⚠️ Invoice {invoice.id} has no pb_invoice_id. Skipping.")
            return False

        unpaid = check_if_invoice_is_unpaid_on_pb(invoice.pb_invoice_id)
        if not unpaid:
            print(f"ℹ️ Invoice {invoice.id} is already paid. Skipping.")
            return False

        deleted = delete_client_invoice(invoice.pb_invoice_id)
        if deleted:
            invoice.status = 'deleted'
            db.session.commit()
            print(f"✅ Invoice {invoice.id} marked as deleted.")
            return True
        else:
            print(f"⚠️ Failed to delete invoice {invoice.id} via PB API.")
            return False
    except Exception as e:
        print(f"❌ Error deleting invoice {invoice.id}: {e}")
        return False