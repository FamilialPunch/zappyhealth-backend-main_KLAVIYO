import os
import base64
from datetime import datetime
from sendgrid.helpers.mail import Mail, Email, Personalization, To, Cc, Bcc, Attachment, FileContent, FileName, FileType, Disposition
from sendgrid import SendGridAPIClient
from config import Config

def send_email_to_support(template_id: str, placeholders: dict):
    from_email = Email(email=os.environ.get('SENDGRID_FROM_EMAIL'), name="Zappy Support")
    personalization = Personalization()
    message = Mail(from_email=from_email)

    if Config.is_production():
        personalization.add_to(To("solutions@zappyhealth.com"))
        personalization.add_bcc(Bcc('Michel@zappyhealth.com'))
    else:
        personalization.add_to(To('prince@bluebash.co'))

    message.add_personalization(personalization)
    message.dynamic_template_data = placeholders
    message.template_id = template_id

    try:
        sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        response = sg.send(message)
        print(f"Email response code: {response.status_code}")
        print(f"Sendgrid email sent to support: solutions@zappyhealth.com")
        return response.status_code
    except Exception as e:
        print(f"Error in sending email: {e}")
        return 400

## Email - customer@zappyhealth.com
def send_email_to_customer_support(template_id: str, placeholders: dict ):
    from_email = os.environ.get('SENDGRID_FROM_EMAIL')
    message = Mail(from_email=from_email)
    personalization = Personalization()

    if Config.is_production():
        personalization.add_to(To(from_email))
        personalization.add_bcc(Bcc('Michel@zappyhealth.com'))
    else:
        personalization.add_to(To('prince@bluebash.co'))

    message.add_personalization(personalization)
    message.dynamic_template_data = placeholders
    message.template_id = template_id

    try:
        sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        response = sg.send(message)
        print(f"Email response code: {response.status_code}")
        print(f"Sendgrid email sent to support: customer@zappyhealth.com")
        return response.status_code
    except Exception as e:
        print(f"Error in sending email: {e.to_dict}")
        return 400

def send_email(user_email, template_id: str, placeholders: dict ):
    from_email = Email(email=os.environ.get('SENDGRID_FROM_EMAIL'), name="Zappy Health")
    message = Mail(from_email=from_email)
    personalization = Personalization()

    if Config.is_production():
        personalization.add_to(To(user_email))
        personalization.add_bcc(Bcc('Michel@zappyhealth.com'))
    else:
        personalization.add_to(To('prince@bluebash.co'))

    message.add_personalization(personalization)
    message.dynamic_template_data = placeholders
    message.template_id = template_id

    try:
        sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        response = sg.send(message)
        print(f"Email response code: {response.status_code}")
        print(f"Sendgrid email sent to user: {user_email}")
        return response.status_code
    except Exception as e:
        print(f"Error in sending email: {e}")
        return 400

def send_order_filtered_csv(csv_data, email, placeholders):
    from_email = os.environ.get('SENDGRID_FROM_EMAIL')
    message = Mail(from_email=from_email)
    personalization = Personalization()

    if Config.is_production():
        personalization.add_to(To(email))
        personalization.add_bcc(Bcc("prince@bluebash.co"))
    else:
        personalization.add_to(To("prince@bluebash.co"))

    message.add_personalization(personalization)
    message.dynamic_template_data = placeholders
    current_date = datetime.today().strftime('%m-%d-%y')
    if csv_data:
        encoded_file1 = base64.b64encode(csv_data.encode()).decode()
        file_name = f"{current_date}-Order-Requested-Data.csv"
        attachment1 = Attachment(
            FileContent(encoded_file1),
            FileName(file_name),
            FileType("text/csv"),
            Disposition("attachment")
        )
        message.add_attachment(attachment1)
    message.template_id = "d-670d0259a89549319bd25446c3e81b75"
    try:
        sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        response = sg.send(message)
        print(f"Email sent! Status Code: {response.status_code}")
    except Exception as e:
        print(f"Error sending email: {str(e)}")

def send_email_with_attachment(csv_data, csv_data1, csv_data2):
    from_email = os.environ.get('SENDGRID_FROM_EMAIL')
    message = Mail(from_email=from_email)
    personalization = Personalization()

    if Config.is_production():
        personalization.add_to(To("solutions@zappyhealth.com"))
        personalization.add_bcc(Bcc('Michel@zappyhealth.com'))
        personalization.add_cc(Cc("prince@bluebash.co"))
        personalization.add_cc(Cc("tiann.zappy@gmail.com"))
        personalization.add_cc(Cc("solutions@covidchecktoday.com"))
    else:
        personalization.add_to(To("prince@bluebash.co"))

    message.add_personalization(personalization)
    current_date = datetime.today().strftime('%m-%d-%y')
    if csv_data:
        encoded_file = base64.b64encode(csv_data.encode()).decode()
        file_name = f"{current_date}-Patients-With-Paid-Invoice-No-Order.csv"
        attachment = Attachment(
            FileContent(encoded_file),
            FileName(file_name),
            FileType("text/csv"),
            Disposition("attachment")
        )
        message.add_attachment(attachment)

    if csv_data1:
        encoded_file1 = base64.b64encode(csv_data1.encode()).decode()
        file_name = f"{current_date}-VF-Missing-Order-Date-Patients.csv"
        attachment1 = Attachment(
            FileContent(encoded_file1),
            FileName(file_name),
            FileType("text/csv"),
            Disposition("attachment")
        )
        message.add_attachment(attachment1)

    if csv_data2:
        encoded_file2 = base64.b64encode(csv_data2.encode()).decode()
        file_name = f"{current_date}-Daily-Patient-Report.csv"
        attachment2 = Attachment(
            FileContent(encoded_file2),
            FileName(file_name),
            FileType("text/csv"),
            Disposition("attachment")
        )
        message.add_attachment(attachment2)
    message.template_id = "d-248501e6d4ea457fa540cca3cabe657a"
    try:
        sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        response = sg.send(message)
        print(f"Email sent! Status Code: {response.status_code}")
    except Exception as e:
        print(f"Error sending email: {str(e)}")
