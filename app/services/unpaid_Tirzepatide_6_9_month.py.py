from app.models import FormRequest, PbInvoice, Tag
from app.services import delete_client_invoice
import time
import csv
from app import db

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

aa = FormRequest.query.join(PbInvoice, FormRequest.pb_invoice).filter( PbInvoice.status == "unpaid", FormRequest.medication == "Tirzepatide", FormRequest.preferred_plan.in_(["9 month", "6 month"]) ).all()

count = 1
for a in aa:
    pb_invoice_metadata = a.pb_invoice.pb_invoice_metadata or {}
    print(f"count: {count}")
    count += 1
    print(f"Clent Record ID: {a.client_record_id}")
    if not a.client_record or a.client_record.id == "6662b77639380a84857ab759":
            print(f"Skipping test account -- Prince")
            continue
    names = get_tags(a.client_record.related_tags)
    if "Sts_cancelled" in names:
        print("client_record Sts_cancelled")
        print('-'*100)
        continue
    print(f"Medication: {a.medication}")
    print(f"Preferred Plan: {a.preferred_plan}")
    print(f"Pb Invoice status : {a.pb_invoice.status}")
    print(f"Pb Invoice ID: {a.pb_invoice.pb_invoice_id}")
    print(f"Pb Invoice number: {pb_invoice_metadata.get('invoiceNumber')}")
    print('-'*100)
    print("Deleting invoice...")
    api_status = delete_client_invoice(a.pb_invoice.pb_invoice_id)
    if api_status:
        print(f"Invoice deleted successfully for client record ID {a.client_record_id}.")
        invoice = PbInvoice.query.filter(PbInvoice.pb_invoice_id == a.pb_invoice.pb_invoice_id).first()
        invoice.status = "deleted"
        db.session.commit()
        print(f"Invoice status updated to deleted for client record ID {a.client_record_id} ")
    else:
        print(f"Invoice deleted Failed for client record ID {a.client_record_id} ")
    time.sleep(5)
    print("-"*100)



with open('deleted_client_invoice.csv', mode='w', newline='') as file:
    writer = csv.writer(file)

    writer.writerow([
        "Count", "Client Record ID", "Client Email", "Medication",
        "Preferred Plan", "Pb Invoice Status", "Pb Invoice ID",
        "Pb Invoice Number"
    ])
    count = 1
    for a in aa:
        pb_invoice_metadata = a.pb_invoice.pb_invoice_metadata or {}
        if not a.client_record or a.client_record.id == "6662b77639380a84857ab759":
            print(f"Skipping test account -- Prince")
            continue
        names = get_tags(a.client_record.related_tags)
        if "Sts_cancelled" in names:
            print("client_record Sts_cancelled")
            print('-'*100)
            continue
        client_email = a.client_record.email if a.client_record else "N/A"
        invoice_number = pb_invoice_metadata.get('invoiceNumber')
        print(f"count: {count}")
        print(f"Client Record ID: {a.client_record_id}")
        print(f"Client email: {client_email}")
        print(f"Medication: {a.medication}")
        print(f"Preferred Plan: {a.preferred_plan}")
        print(f"Pb Invoice status: {a.pb_invoice.status}")
        print(f"Pb Invoice ID: {a.pb_invoice.pb_invoice_id}")
        print(f"Pb Invoice number: {invoice_number}")
        print('-'*100)
        writer.writerow([count,a.client_record_id,client_email,a.medication,a.preferred_plan,a.pb_invoice.status,a.pb_invoice.pb_invoice_id,invoice_number])
        count += 1