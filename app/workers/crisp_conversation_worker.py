import json, os
from app.services import *
from celery import shared_task
from docx import Document
from datetime import datetime, timedelta
from ..database import db
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
load_dotenv()

from app.models import CrispSession
from app.services import get_conversations, conversation_messages, people_profile

os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
model = ChatOpenAI(model="gpt-4o")
parser = StrOutputParser()

def make_questions_answers(messages):
    template = ChatPromptTemplate.from_messages([
        (
            "system",
            """
                Extract important Q&A pairs from the following chat session to help train an AI model. Each Q&A pair should include a question from the user and the corresponding answer from the assistant.
                Try to extract only the useful content from the messages.

                ** Rules **
                Return Q&N only in json format.
                In response don't include '''json.
                Only return array of dictiinaries.

                Chat Session Messages :-->
                {messages}
            """
        ),
    ])
    chain = template | model | parser
    return chain.invoke({"messages": messages})

@shared_task
def make_qna():
    sessions = CrispSession.query.all()
    count = 0
    json_data = {}
    for session in sessions:
        messages = session.conversation_messages
        print(f"Messages --> {messages}")
        if messages:
            count = count + 1
            print(count)
            print(count)
            print(count)
            print(count)
            print(count)
            if count > 1436:
                print("STARTED")
                print("STARTED")
                print("STARTED")
                data = make_questions_answers(messages)
                data = json.loads(data)
                json_data[session.crisp_session_id] = data
                print(data)

    with open("qa_pairs_final.json", "w") as file:
        json.dump(json_data, file, indent=4)

@shared_task
def save_data_to_db():
    page_number = 1
    while True:
        print(f"============= Page Number --> {page_number} ========================")
        print(f"============= Page Number --> {page_number} ========================")
        print(f"============= Page Number --> {page_number} ========================")
        print(f"============= Page Number --> {page_number} ========================")
        conversation_data = get_conversations(page_number)
        conversations = conversation_data.get('data', [])
        if not conversations:
            break
        for conversation in conversations:
            session_id = conversation.get("session_id")
            session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
            if session:
                print("Continuing due to already backed up data")
                continue

            people_id = conversation.get("people_id")
            messages = conversation_messages(session_id)
            people_data = people_profile(people_id)
            messages = messages.get('data', [])
            collected_messages = []
            print(f"Raw messages --> {messages}")
            for message in messages:
                if message.get('type') == 'text':
                    print(session_id)
                    print(message.get('user', {}))
                    if message.get('from') == 'operator':
                        print("Operator")
                        print("Operator")
                        print("Operator")
                        user = message.get('user', {}).get('nickname', '')
                        if user.lower() == "zappy":
                            role = "OPEN AI BOT"
                        else:
                            role = "Human Agent"
                        msg = {'role': role, 'content': message.get('content')}
                        collected_messages.append(msg)
                        print("=====================================")
                        print("=====================================")
                        print("=====================================")
                        print("=====================================")
                    else:
                        print("User")
                        print("User")
                        print("User")
                        msg = {'role': 'Customer', 'content': message.get('content')}
                        collected_messages.append(msg)
                        print("-------------------------------------")
                        print("-------------------------------------")
                        print("-------------------------------------")
                        print("-------------------------------------")
                elif message.get('type') == 'field' and message.get('from') == 'operator':
                    content = message.get('content', {}).get('id')
                    if (content == 'customer_question') or (content == 'field_00151736-898b-440e-ad27-bc3349420346'):
                        chat = message.get('content', {}).get('value')
                        msg = {'role': 'Customer', 'content': chat}
                        collected_messages.append(msg)
            print(f"Collected messages --> {collected_messages}")
            session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
            if session:
                session.conversation_messages = json.dumps(collected_messages)
                session.conversation_data = conversation
                session.raw_message_data = messages
                session.people_id = people_id
                session.people_data = people_data.get("data", {})
                session.email = people_data.get("data").get("email")
                session.phone_number = people_data.get("data", {}).get("person", {}).get("phone")
                db.session.commit()
            else:
                valid_till = datetime.utcnow() + timedelta(days=2)
                session = CrispSession(
                    crisp_session_id=session_id,
                    people_id=people_id,
                    conversation_data=conversation,
                    raw_message_data = messages,
                    people_data=people_data.get("data", {}),
                    email=people_data.get("data").get("email"),
                    phone_number = people_data.get("data", {}).get("person", {}).get("phone"),
                    conversation_messages=json.dumps(collected_messages),
                    assigned_to_bot=False,
                    valid_till=valid_till
                )
                db.session.add(session)
                db.session.commit()
        page_number += 1

def save_data_to_db_and_doc(limit=100):
    doc = Document()
    doc.add_heading('Crisp Conversation Logs (First 100)', 0)
    page_number = 1
    total_conversations_processed = 0
    while total_conversations_processed < limit:
        print(f"============= Page Number --> {page_number} ========================")
        conversation_data = get_conversations(page_number)
        conversations = conversation_data.get('data', [])
        if not conversations:
            break
        for conversation in conversations:
            if total_conversations_processed >= limit:
                break
            session_id = conversation.get("session_id")
            messages = conversation_messages(session_id)
            messages = messages.get('data', [])
            collected_messages = []
            doc.add_heading(f"Session: {session_id}", level=1)
            for message in messages:
                if message.get('type') == 'text':
                    if message.get('from') == 'operator':
                        user = message.get('user', {}).get('nickname', '')
                        role = "OPEN AI BOT" if user.lower() == "zappy" else "Human Agent"
                        content = message.get('content')
                        collected_messages.append({'role': role, 'content': content})
                        doc.add_paragraph(f"{role}: {content}")
                    else:
                        content = message.get('content')
                        collected_messages.append({'role': 'Customer', 'content': content})
                        doc.add_paragraph(f"Customer: {content}")
                elif message.get('type') == 'field' and message.get('from') == 'operator':
                    content = message.get('content', {}).get('id')
                    if content in ['customer_question', 'field_00151736-898b-440e-ad27-bc3349420346']:
                        chat = message.get('content', {}).get('value')
                        collected_messages.append({'role': 'Customer', 'content': chat})
                        doc.add_paragraph(f"Customer: {chat}")
            session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
            if session:
                session.conversation_messages = json.dumps(collected_messages)
                db.session.commit()
            else:
                valid_till = datetime.utcnow() + timedelta(days=2)
                session = CrispSession(
                    crisp_session_id=session_id,
                    conversation_messages=json.dumps(collected_messages),
                    assigned_to_bot=False,
                    valid_till=valid_till
                )
                db.session.add(session)
                db.session.commit()
            total_conversations_processed += 1
        page_number += 1
    doc.save('crisp_conversations_100.docx')
    print("✅ Saved first 100 conversations to crisp_conversations_100.docx")

@shared_task
def assigned_to_bot_conversations():
    page_number = 1
    while True:
        print(f"============= Page Number --> {page_number} ========================")
        print(f"============= Page Number --> {page_number} ========================")
        print(f"============= Page Number --> {page_number} ========================")
        print(f"============= Page Number --> {page_number} ========================")
        conversation_data = get_conversations(page_number)
        conversations = conversation_data.get('data', [])

        if not conversations:
            break
        for conversation in conversations:
            session_id = conversation.get("session_id")
            print(conversation['assigned'])
            print(conversation['assigned'])
            print(conversation['assigned'])
            print(conversation['assigned'])
            if conversation['assigned'] == None:
                session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
                if session:
                    session.set_assigned_to_bot_true()
                    print(f"Assigned to Bot --> {session_id}")
                    print(f"Assigned to Bot --> {session_id}")
                    print(f"Assigned to Bot --> {session_id}")

        page_number += 1

