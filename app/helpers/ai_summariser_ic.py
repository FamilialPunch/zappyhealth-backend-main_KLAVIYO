import os
import ast
import time
from sqlalchemy import desc, func
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain.output_parsers.json import SimpleJsonOutputParser
from langchain_core.output_parsers import StrOutputParser
from datetime import timedelta, datetime
import re

from app.database import db
from app.models import  FormRequest, AiPrompt, PR_FORMS, DISCOUNTS, Tag, PLANS_DICT, PbSession, Discount
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
PATTERN = r"([A-Za-z]+(?: [A-Za-z]+)*) (\d+(\.\d+)?)"

NEW_FORMS = {
    "678ed1c9476f31444fb9b9b6": "Semaglutide",
    "67908a36ba70b4b946737d00": "Tirzepatide",
    "678a087f8639ad4f5c852292": "Semaglutide",
    "678a07358639ad4f5c851fc4": "Semaglutide",
    "67901483b91d415245e2be6c": "Tirzepatide",
    "67901066b91d415245e277f0": "Tirzepatide",
    "67d138817568c354bc68be83": "Semaglutide",
    "67d139407568c354bc68c1b0": "Tirzepatide",
    "67d135d17568c354bc68b70d": "Zepbound",
    "67dde1c47928baa677c166b7": "Wegovy",
    "682cc9b0296113b2f41ea42b": "Liraglutide",
    "685c7074e5286050cb4c6abf": "Semaglutide"
}
PLANS_MAPPING = {
    '2-Month': "2 month",
    '2-Month Starter': "2 month",
    '3-Month': "3 month",
    '3-Month Starter': "3 month",
    '6-Month': "6 month",
    '6-Month Starter': "6 month",
    '9-Month': "9 month",
    '9-Month Starter': "9 month",
}
PLANS_PATTERN = r"^(.*?)(?=\s*Package|$)"
METABOLIC_HEALTH = {
    "NAD+ (Injection) – Supports energy & metabolism. $175/month": "NAD+",
    "NAD+ (Nasal Spray) – Needle-free energy & cognitive support. $170/month": "NAD+ Nasal Spray",
    "Glutathione – Detox and inflammation support $119/month": "Glutathione",
    "Sermorelin – Sleep and recovery aid $239/month": "Sermorelin",
    "Longevity Life Stack: NAD+ spray, Glutathione, and Sermorelin (starter dose) — boosts energy, supports recovery, and promotes healthy aging. Save $95 – $279/month": "Longevity Life Stack",
    "Longevity Lite Stack: NAD+ spray, Glutathione, and Sermorelin (starter dose) — boosts energy, supports recovery, and promotes healthy aging. Save $95 – $279/month": "Longevity Lite Stack",
    "Recovery Boost Stack: NAD+ (injectable) and Glutathione — speeds up recovery and helps reduce inflammation. Save $35 – $259/month": "Recovery Boost Stack",
    "Deep Sleep Stack: Sermorelin and NAD+ spray — improves sleep and supports overnight repair. Save $50 – $289/month": "Deep Sleep Stack"
}

def form_data_filler(form_request_id):
    form_request = FormRequest.query.get(form_request_id)
    if form_request is None:
        print(f"No form request found for ID: {form_request_id}")
        return

    form_id = form_request.form_id
    drug_name = NEW_FORMS.get(form_id)

    if form_id == "6463f6478b54b82d2bff1bae":
        form_request.insurance = True

    field_mapping = {
        "Do you have any preference for the medication prescribed?": "preferred_medications",
        "Do you have any preference for the supplements or medications you're taking for longevity?": "preferred_medications",
        "Do you have a preference for the dose of Zepbound?": "preferred_dose_for_zepbound",
        "Do you have a preference for the dose of Wegovy?": "preferred_dose_for_wegovy",
        f"Do you have a preference for your next dose of {drug_name}?": "preferred_medications_with_dose",
        "Do you have a preference for your next dose of Tirzepatide (e.g., Zepbound, Mounjaro) or Semaglutide (e.g., Wegovy, Ozempic)?": "preferred_medications_with_dose",
        "What program duration are you interested in?": "preferred_plan",
        "What is your dosing preference?": "goals",
        "Patient Current Weight (lbs)": "weight",
        "What is your weight today (or last measured)?": "weight",
        "What are your goals with this program?": "goals",
        "Please enter any promotional code and, if you remember, the name of the person who referred you so we can thank them!": "promo_code",
        "Do any of the following conditions apply to you? Please review carefully before proceeding.": "contraindications",
        "You indicated that one or more of the above conditions apply to you.": "contraindications_long_question",
        "Do you have any additional concerns, medications, or medical conditions that are not on this list that you would like for us to know about?": "contraindications_long_question",
        "Stay in the loop with your order! Can we send you updates by Email and SMS?": "notification_consent"

    }

    if not form_request.form_request_data or "completedForm" not in form_request.form_request_data:
        print(f"Invalid form request data structure for ID: {form_request_id}")
        return

    questionnaire = form_request.form_request_data["completedForm"].get('answers', [])
    if not isinstance(questionnaire, list):
        print(f"Invalid questionnaire format for ID: {form_request_id}")
        return

    plan_string = ''
    contraindications_answer = ''
    for answer in questionnaire:
        question_title = answer.get('question').get('title')
        if question_title in field_mapping:
            model_field = field_mapping[question_title]
            answer_string = ', '.join(answer.get('answers', [])) if answer.get('answers') else answer.get('answer')
            if model_field == "preferred_plan":
                match = re.match(PLANS_PATTERN, answer_string)
                answer_string_lower = answer_string.lower()  # Avoid redundant .lower() calls

                if PLANS_DICT.get(answer_string, None):
                    setattr(form_request, model_field, PLANS_DICT[answer_string])
                elif match:
                    plan_key = match.group(1).strip()
                    mapped_duration = PLANS_MAPPING.get(plan_key, None)
                    if mapped_duration:
                        setattr(form_request, model_field, mapped_duration)
                    else:
                        print(f"Warning: No mapping found for plan duration '{plan_key}'")
                elif "monthly" in answer_string_lower:
                    setattr(form_request, model_field, "Month to month")
                else:
                    print(f"Warning: No mapping found for plan duration '{answer_string}'")

                plan_string = answer_string
                if "starter" in plan_string.lower():
                    setattr(form_request, "starter_pack", True)
            elif model_field == "preferred_medications_with_dose":
                match = re.match(PATTERN, answer_string)
                setattr(form_request, "preferred_medications", match.group(1))
                setattr(form_request, "medication", match.group(1))
                setattr(form_request, "dose", match.group(2))
                setattr(form_request, "preferred_dose", match.group(2))
            elif model_field == "preferred_medications":

                if METABOLIC_HEALTH.get(answer_string, None):
                    setattr(form_request, "preferred_medications", METABOLIC_HEALTH.get(answer_string))
                    setattr(form_request, "medication", METABOLIC_HEALTH.get(answer_string))
                    setattr(form_request, "preferred_plan", "Month to month")
                else:
                    setattr(form_request, "preferred_medications", answer_string)
                    setattr(form_request, "medication", answer_string)

                if answer_string == "Semaglutide":
                    setattr(form_request, "dose", '0.25')
                elif answer_string == "Tirzepatide":
                    setattr(form_request, "dose", '2.5')
                elif answer_string == "Liraglutide":
                    setattr(form_request, "dose", '0.6')

            elif model_field == "goals":
                if 'escalation' in answer_string.lower():
                    setattr(form_request, model_field, "Escalation")
                elif 'maintenance' in answer_string.lower():
                    setattr(form_request, model_field, "Maintenance")
            elif model_field == "preferred_dose_for_zepbound" or model_field == "preferred_dose_for_wegovy":
                match = re.findall(r"\d+(?:\.\d+)?", answer_string)
                zep_dose = match[0] if match else None
                setattr(form_request, "dose", zep_dose)
                setattr(form_request, "preferred_dose", zep_dose)
                setattr(form_request, "preferred_plan", "Month to month")
            elif model_field == "contraindications":
                contraindications_answer = f"<b>Question:</b> {question_title}<br><br>Client Chooses these options:<br>" + answer_string + "<br><br>"
            elif model_field == "contraindications_long_question":
                contraindications_answer = contraindications_answer + f"<br><b>Question:</b> {question_title}<br><b>Answer</b>: {answer_string}"  
                setattr(form_request, "contraindications", contraindications_answer)
            else:
                setattr(form_request, model_field, answer_string)

    if drug_name:
        setattr(form_request, "preferred_medications", drug_name)
        setattr(form_request, "medication", drug_name)


    if "starter" in plan_string.lower():
        setattr(form_request, 'goals', "Escalation")

        if NEW_FORMS.get(form_id) == "Semaglutide":
            setattr(form_request, "dose", '0.25')
        elif NEW_FORMS.get(form_id) == "Tirzepatide":
            setattr(form_request, "dose", '2.5')

    db.session.commit()
    print(f"Form data updated for form request ID: {form_request_id}")

def process_for_discount(form_request_id):
    form_request = FormRequest.query.get(form_request_id)
    if (form_request.form_id == "6517100f59761126ff10ba53"):
        return "No need to add discount."

    ic_promo_code = form_request.promo_code or ""
    discount = Discount.query.filter(func.lower(Discount.code) == ic_promo_code.lower(), Discount.status == True).first()
    if discount:
        form_request.discount = str(discount.id)
        form_request.discount_dict =  discount.to_dict()
    else:
        form_request.discount = ''
    db.session.commit()

def assign_pb_session_to_form_request(form_request_id):
    form_request = FormRequest.query.get(form_request_id)
    form_request_created_at = form_request.created_at
    start_date = form_request_created_at - timedelta(days=10)
    end_date = form_request_created_at + timedelta(days=10)
    forms_count = FormRequest.query.filter_by(client_record_id=form_request.client_record_id).count()
    if forms_count == 1:
        first_upcoming_session = (
            PbSession.query
            .filter(
                PbSession.client_record_id == form_request.client_record_id,
                PbSession.session_date >= start_date,
                PbSession.session_date <= end_date
            )
            .order_by(PbSession.session_date)
            .first()
        )
        if first_upcoming_session and first_upcoming_session.form_request_id and first_upcoming_session.virtual_follow_up:
            if not first_upcoming_session.virtual_follow_up.completed == True:
                first_upcoming_session.form_request_id = form_request.id
                db.session.commit()
        elif first_upcoming_session:
            first_upcoming_session.form_request_id = form_request.id
            db.session.commit()

def process_form_with_ai_ic(form_request_id):
    try:
        form_request = FormRequest.query.get(form_request_id)
        if not form_request:
            return "No Request Found"

        if not form_request.completed:
            return "Form request is not completed yet"

        if form_request.ai_processed:
            return "Already processed by AI"

        form_detail = PR_FORMS.get(form_request.form_id)
        if form_detail.get('ai_prompt'):
            prompts = form_detail.get('ai_prompt')
        else:
            return "No AI Prompt Found"

        for prompt_detail in prompts:
            column_name = prompt_detail.get('column')
            prompt_name = prompt_detail.get('prompt')
            process_for_prompt(form_request, prompt_name, column_name)

        form_request.ai_processed = True
        db.session.commit()
        form_data_filler(form_request_id)
        process_for_discount(form_request_id)
    except Exception as e:
        db.session.rollback()
        print(e)
        return None

def process_for_prompt(form_request, prompt_name, column_name):
    ai_prompt = AiPrompt.query.filter_by(name=prompt_name, pb_form_id=form_request.form_id).first()

    if not ai_prompt:
        ai_prompt = AiPrompt.query.filter_by(name=prompt_name, pb_form_id=None).first()
        print("SPECIFIC PROMPT NOT FOUND")
    else:
        print("SPECIFIC PROMPT FOUND")

    system_prompt = f"""{ai_prompt.prompt}
    Patient Preferred Medication: {form_request.preferred_medications or "N/A"}
    Patient Preferred Dose: {f"{form_request.preferred_dose} mg" if form_request.preferred_dose else "N/A"}
    Prescribed Medication: {form_request.medication or "N/A"}
    Prescribed Dose: {f"{form_request.dose} mg" if form_request.dose else "N/A"}
    """
    prompt_template = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("user", "{input}")
        ]
    )
    print(prompt_template)
    model = ChatOpenAI(model=ai_prompt.model)
    parser = StrOutputParser()
    chain = prompt_template | model | parser
    time.sleep(2)
    response = chain.invoke({"input": form_request.form_request_data})
    setattr(form_request, column_name, response)
    db.session.commit()

def process_prompt_refresh_endpoint(form_request, column_name):
    try:
        form_detail = PR_FORMS.get(form_request.form_id)
        for prompt in form_detail.get('ai_prompt', []):
            if prompt.get("column") == column_name:
                prompt_name = prompt.get("prompt")
                break

        if prompt_name is None:
            raise ValueError("Prompt name not found in form details")

        process_for_prompt(form_request, prompt_name, column_name)

    except Exception as e:
        print(e)
