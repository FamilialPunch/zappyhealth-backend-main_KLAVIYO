import os, json
from app.helpers.replier import prepare_prompt_and_chain, get_context
from app.helpers.prompts import ( 
    order_related_template, 
    general_template, 
)
from app.helpers.message_decoders import audio_message_decoder, image_message_decoder
from celery import shared_task
from config import settings
from app.services import (
    check_assignee,
    verify_customer_otp,
    send_message, 
    send_prompt_and_otp_to_user, 
    update_visitor_details, 
    update_guest_visitor_details,
    update_practice_better_link,
    send_email_prompt,
    invoke_intent_classifier,
    get_customer_order_from_sheet_string,
    validate_otp,
)
from app.models import CrispSession, TestSession, ClientRecord, MessageStore, Category, Order
from app.helpers.embeddings_helper import similarity_search, retrieve_intents
from ..database import db
from sqlalchemy import desc
from celery.contrib import rdb

@shared_task
def handle_existing_customer(website_id, session_id, email, user_type, data):
    settings.REDIS_CLIENT.set(f"{session_id}_data", json.dumps(data))
    send_otp_to_customer(email, session_id, website_id)

@shared_task
def send_otp_to_customer(email, session_id, website_id):
    existing_conversation = CrispSession.query.filter_by(crisp_session_id=session_id).first()
    email = email.strip().lower()
    client = ClientRecord.query.filter_by(email=email).first()

    if client:
        existing_conversation.client_record_id = client.id
        db.session.commit()

    if client and client.mobile_phone:
        number = add_country_code(email, client.mobile_phone)
        send_prompt_and_otp_to_user(website_id, session_id, number)
        update_visitor_details(website_id, session_id, client.first_name, client.email, number)
    else:
        email = getattr(client, 'email', None)
        update_guest_visitor_details(website_id, session_id, email)
        reply = "We are unable to verify your account as we do not have your phone number. You can still continue with your queries. For assistance, you can connect with customer support at 619-332-2777 or customer@zappyhealth.com."
        if check_assignee(session_id):
            existing_conversation.set_assigned_to_bot_true()
        send_message(website_id, session_id, reply)

@shared_task
def verify_customer_customer_otp(website_id, session_id, otp):
    conversation = CrispSession.query.filter_by(crisp_session_id=session_id).first()
    client = ClientRecord.query.get(conversation.client_record_id)
    number = add_country_code(client.email, client.mobile_phone)
    status = None
    otp_error_message = None

    if validate_otp(otp):
        status = verify_customer_otp(number, otp)
    else:
        otp_error_message = "Please enter a valid 6-digit OTP number!"

    attempt_count = settings.REDIS_CLIENT.get(f"{session_id}_login")
    if attempt_count is not None:
        attempt_count = int(attempt_count.decode('utf-8'))
        attempt_count += 1
    else:
        attempt_count = 1

    settings.REDIS_CLIENT.set(f"{session_id}_login", str(attempt_count))

    if status == "approved":
        conversation.verified = True
        db.session.commit()
        query = settings.REDIS_CLIENT.get(session_id)
        data = settings.REDIS_CLIENT.get(f"{session_id}_data")
        update_practice_better_link(website_id, session_id, client.id)

        if data:
            data =  json.loads(data)
            if data.get('customer_question'):
                intent_classifier(data.get('customer_question'), session_id, website_id, 'text')
            else:
                reply = process_non_empty_keys(data, client)
                send_message(website_id, session_id,  reply)

            if check_assignee(session_id):
                conversation.set_assigned_to_bot_true()
        else:
            intent_classifier(query.decode('utf-8'), session_id, website_id, 'text')
        send_message(website_id, session_id,  "Let us know how we can assist you further!")
        settings.REDIS_CLIENT.delete(f"{session_id}_login")
    else:
        if attempt_count <= 3:
            if otp_error_message:
                send_prompt_and_otp_to_user(website_id, session_id, number, False, otp_error_message)
            else:
                send_message(website_id, session_id, "Authentication Failed. Please try again!")
                send_prompt_and_otp_to_user(website_id, session_id, number)
        else:
            send_message(website_id, session_id, "It looks like there is an issue with your login. You can still proceed as a guest user and ask your questions. I'm here to help!")
            settings.REDIS_CLIENT.delete(f"{session_id}_login")

@shared_task
def update_guest_user_data(website_id, session_id, email):
    settings.REDIS_CLIENT.set(f"{session_id}_email", email)
    update_guest_visitor_details(website_id, session_id, email)

@shared_task
def intent_classifier(query, session_id, website_id, chat_type, test_session = False):
    print("===================================================================================================")
    print("===================================================================================================")
    print("===================================================================================================")
    print(f"QUERY --> {query}")
    print(f"QUERY --> {query}")
    print(f"QUERY --> {query}")
    print(f"QUERY --> {query}")
    print(f"QUERY --> {query}")
    print(f"QUERY --> {query}")
    print("===================================================================================================")
    print("===================================================================================================")
    print("===================================================================================================")
    messages = MessageStore.query.filter_by(session_id=session_id).order_by(desc(MessageStore.id)).limit(4).all()

    if chat_type == "audio":
        query = audio_message_decoder(query.get('url'))
    elif chat_type == "file" and query.get('type', "").startswith("image"):
        query = image_message_decoder(query.get('url'))

    messages = format_messages(messages)
    last_intent = settings.REDIS_CLIENT.get(f"{session_id}_intent")
    intent = invoke_intent_classifier(query, messages, last_intent)

    if test_session:
        conversation = TestSession.query.get(session_id)
    else:
        conversation = CrispSession.query.filter_by(crisp_session_id=session_id).first()

    print("===================================================================================================")
    print("===================================================================================================")
    print("===================================================================================================")
    print(f"INTENT --> {intent}")
    print(f"INTENT --> {intent}")
    print(f"INTENT --> {intent}")
    print(f"INTENT --> {intent}")
    print(f"INTENT --> {intent}")
    print(f"INTENT --> {intent}")
    print("===================================================================================================")
    print("===================================================================================================")
    print("===================================================================================================")

    ### save intent in redis
    settings.REDIS_CLIENT.set(f"{session_id}_intent", intent)

    data = ""
    guest_email = ""
    order_data = ""
    guest_email = settings.REDIS_CLIENT.get(f"{session_id}_email")
    if guest_email:
        guest_email = guest_email.decode('utf-8')

    if conversation.verified == True:
        client = ClientRecord.query.get(conversation.client_record_id)

        current_user_name = client.first_name
        current_user_email = client.email
        login_status = "LOGGED IN"
    else:
        current_user_name = ""
        current_user_email = ""
        login_status = "GUEST USER"

    if intent == 'Order Related Inquiries':
        template = order_related_template()
        if test_session:
            conversation.mark_verified()
            client = ClientRecord.query.get(conversation.client_record_id)
            order = get_client_latest_order(client)
            order_data = get_customer_order_from_sheet_string(order)
        elif conversation.verified == False:
            settings.REDIS_CLIENT.set(session_id, query)
            if guest_email:
                send_otp_to_customer(guest_email, session_id, website_id)
            else:
                send_email_prompt(website_id, session_id)
            return True
        else:
            order = get_client_latest_order(client)
            order_data = get_customer_order_from_sheet_string(order)
    else:
        if check_intent_present(intent):
            data = retrieve_intents(query)
            print("===================================================================================================")
            print("===================================================================================================")
            print("===================================================================================================")
            print(f"Knowledge Base --> {data}")
            print("===================================================================================================")
            print("===================================================================================================")
            print("===================================================================================================")
            # data = similarity_search(query, intent)
        template = general_template()

    # if intent == 'order_related':
    #     template = order_related_template
    #     if conversation.verified == False:
    #         settings.REDIS_CLIENT.set(session_id, query)
    #         if guest_email:
    #             send_otp_to_customer(guest_email, session_id, website_id)
    #         else:
    #             send_email_prompt(website_id, session_id)
    #         return True
    #     else:
    #         data = get_customer_order_from_sheet_string(client.email)
    # elif intent == "running_program":
    #     template = program_related_template
    #     # data = get_context(query, "general_qna_website_crisp")
    # elif intent == 'account_related':
    #     template = account_related_template
    # elif intent == 'pricing':
    #     template = pricing_template
    #     # data = get_context(query, "general_qna_website_crisp")
    # elif intent == 'general':
    #     data = similarity_search(query, intent.title())
    #     template = general_template
    #     # data = get_context(query, "general_qna_website_crisp")
    # elif intent == 'unable_to_find_intent':
    #     template = unable_to_find_intent_template

    chain = prepare_prompt_and_chain(session_id, template)

    reply = chain.invoke(
        {
            "data": data,
            "input": query,
            "current_user_name": current_user_name,
            "current_user_email": current_user_email,
            "login_status": login_status,
            "order_data": order_data
        },
        config={"configurable": {"session_id": session_id }}
    )

    if test_session:
        return reply.content
    else:
        send_message(website_id, session_id, reply.content)

def check_intent_present(name_to_check):
    categories = Category.query.all()
    category_names = [category.name for category in categories]
    if name_to_check in category_names:
        return True
    else:
        return False

def format_messages(messages):
    formatted_messages = []
    for msg in messages:
        message = msg.message
        role = message.get('data').get('type')
        content = message.get('data').get('content')
        formatted_messages.append((role, content))
    return formatted_messages

def add_country_code(email: str, phone_number: str) -> str:
    phone_number = phone_number.strip()
    if phone_number.startswith('+'):
        return phone_number
    if email == "hayk@zappyhealth.com":
        return f"+3{phone_number}"
    if email == "prince@bluebash.co":
        return f"+91{phone_number}"
    digits = ''.join(filter(str.isdigit, phone_number))
    return f"+1{digits}"

def handle_dose_schedule(latest_order):
    if not latest_order:
        return (
            "It appears we don't have any orders on file for you at the moment.\n\n"
            # "You are a registered user with ZappyHealth, but you need to book your call today and get a consultation.\n\n"
            # "We have two programs for you:\n"
            # "  - Virtual consultation\n"
            # "  - Video consultation\n\n"
            # "Book today to start your weight loss journey with ZappyHealth and achieve your goals."
        )
    return f"Your weekly dose is {latest_order.initial_dose} mg."

def get_client_latest_order(client_record):
    main_order = Order.query.filter(
                    Order.client_record_id == client_record.id,
                    Order.parent_order_id.is_(None),
                ).order_by(Order.order_date.desc()).first()
    return  main_order

def process_non_empty_keys(data, client_record):
    latest_order = get_client_latest_order(client_record)
    response = ""
    for key, value in data.items():
        if value:
            handler = handlers.get(key)
            if handler:
                response = handler(latest_order)
    return response

def handle_track_order(latest_order):
    if not latest_order:
        return (
            "It appears we don't have any orders on file for you at the moment.\n\n"
            # "You are a registered user with ZappyHealth, but you need to book your call today and get a consultation.\n\n"
            # "We have two programs for you:\n"
            # "  - Virtual consultation\n"
            # "  - Video consultation\n\n"
            # "Book today to start your weight loss journey with ZappyHealth and achieve your goals."
        )
    tracking_number = latest_order.tracking_number
    order_date = latest_order.order_date.strftime("%m/%d/%Y")
    message = (
        f"Last Order Date: {order_date}\n"
        f"Medication: {latest_order.medication}\n"
        f"Weekly Dose: {latest_order.initial_dose} mg\n"
        f"Units: {latest_order.units}\n"
        f"Pharmacy: {latest_order.pharmacy}\n"
        f"Tracking Number: {tracking_number or 'Not available yet'}\n"
        "-----------------------------"
    )
    if tracking_number:
        message += "\nPlease use the following tracking information to check the delivery status of your order with UPS or FedEx."
    else:
        message += "\nIf your order lacks a tracking number, it may still be processing or the payment could be late. Our team can help."
    return message

handlers = {
    'dose_schedule': handle_dose_schedule,
    'track_order': handle_track_order,
}