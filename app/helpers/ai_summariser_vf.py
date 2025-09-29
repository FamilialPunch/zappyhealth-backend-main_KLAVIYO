import os
import ast
import time
from sqlalchemy import desc
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain.output_parsers.json import SimpleJsonOutputParser
from langchain_core.output_parsers import StrOutputParser
from datetime import timedelta, datetime
import re

from app.database import db
from app.models import VirtualFollowUp, AiPrompt, PR_FORMS, DISCOUNTS, Tag, PLANS_DICT, PbSession, FormRequest
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
PATTERN = r"([A-Za-z]+(?: [A-Za-z]+)*) (\d+(\.\d+)?)"


DOSES_DICT = {
    'Semaglutide': {'0.25 mg': '0.25', '0.5 mg': '0.5', '1 mg': '1', '1.7 mg': '1.7', '2 mg': '2', '2.4 mg': '2.4', 'I am not on any of the above': None, 'Other': None },
    'Wegovy': {'0.25 mg': '0.25', '0.5 mg': '0.5', '1 mg': '1', '1.7 mg': '1.7', '2 mg': '2', '2.4 mg': '2.4', 'I am not on any of the above': None, 'Other': None },
    'Ozempic': {'0.25 mg': '0.25', '0.5 mg': '0.5', '1 mg': '1', '1.7 mg': '1.7', '2 mg': '2', '2.4 mg': '2.4', 'I am not on any of the above': None, 'Other': None },
    'Tirzepatide': {'2.5 mg': '2.5', '5 mg': '5', '7.5 mg': '7.5', '10 mg': '10', '12.5 mg': '12.5', '15 mg': '15', 'I am not on any of the above': None, 'Other': None },
    'Mounjaro': {'2.5 mg': '2.5', '5 mg': '5', '7.5 mg': '7.5', '10 mg': '10', '12.5 mg': '12.5', '15 mg': '15', 'I am not on any of the above': None, 'Other': None },
    'Zepbound': {'2.5 mg': '2.5', '5 mg': '5', '7.5 mg': '7.5', '10 mg': '10', '12.5 mg': '12.5', '15 mg': '15', 'I am not on any of the above': None, 'Other': None },
}


COMBO_ANSWER_DICT={
    "I would like to receive the combination of Tirzepatide with glycine from Boothwyn pharmacy (10% lower dosage)": "Tirzepatide-Glycine",
    "I would like to receive the combination of Tirzepatide with NAD+ from Boothwyn pharmacy (10% lower dosage)": "Tirzepatide-NAD+",
    "I would prefer to switch to an alternative medication or change my plan. (Please contact our customer service)": "No Preference",
    "I am on Semaglutide, and this does not apply to me.": "Semaglutide",
}

def sync_payment_plan(virtual_follow_up_id):
    from app.services import get_pb_client_payment_plans
    virtual_follow_up = VirtualFollowUp.query.get(virtual_follow_up_id)
    client_record = virtual_follow_up.client_record
    plans, has_more = get_pb_client_payment_plans(client_record.id)
    plan = plans[0] if plans else {}
    if plan:
        date = plan.get('nextOccurrenceTriggerDate')
        if date:
            date = datetime.strptime(date, "%Y-%m-%dT%H:%M:%SZ")
            print(date)
        virtual_follow_up.next_payment_date = date
        virtual_follow_up.plan_name = plan.get('name')
        virtual_follow_up.next_invoice_amount = plan.get('recurringCharge', {}).get('amount')
        print(plan.get('nextOccurrenceTriggerDate'))
        print(plan.get('recurringCharge', {}).get('amount'))
        print(plan.get('name'))
        db.session.commit()

def form_data_filler(virtual_follow_up_id):
    virtual_follow_up = VirtualFollowUp.query.get(virtual_follow_up_id)
    if virtual_follow_up is None:
        print(f"No form request found for ID: {virtual_follow_up_id}")
        return

    sema_dose = ""
    teza_dose = ""
    combo_value = None
    metadata_medication = None
    field_mapping = {
        "What is your dosing preference?": "goals",
        "Patient Current Weight (lbs)": "weight",
        "What is your weight today (or last measured)?": "weight",
        "On a scale from 1 to 10,  how happy are you with the progress you have made last month?": "satisfaction",
        "How long is the appetite suppression lasting after injection day?": "appetite_suppression",
        "Are you experiencing any side effects?": "side_effects",
        "What are your goals with this program?": "goals",
        "What medication are you currently on?": "medication",
        "If you are taking semaglutide (or brand names Wegovy or Ozempic), could you confirm your current dose?": "sema_dose",
        "If you are taking Tirzepatide (or brand names Zepbound or Mounjaro), could you confirm your current dose?": "teza_dose",
        "IMPORTANT: Tirzepatide has been removed from the shortage list by the FDA. As a result, most pharmacies no longer carry it and the exact doses you previously received are no longer available nationwide.":"combo_medication"

    }

    if not virtual_follow_up.form_request_data or "completedForm" not in virtual_follow_up.form_request_data:
        print(f"Invalid form request data structure for ID: {virtual_follow_up_id}")
        return

    questionnaire = virtual_follow_up.form_request_data["completedForm"].get('answers', [])
    if not isinstance(questionnaire, list):
        print(f"Invalid questionnaire format for ID: {virtual_follow_up_id}")
        return

    for answer in questionnaire:
        question_title = answer.get('question').get('title')
        if question_title in field_mapping:
            model_field = field_mapping[question_title]
            answer_string = ', '.join(answer.get('answers', [])) if answer.get('answers') else answer.get('answer')

            if model_field == "goals":
                if 'escalation' in answer_string.lower():
                    setattr(virtual_follow_up, model_field, "Escalation")
                elif 'maintenance' in answer_string.lower():
                    setattr(virtual_follow_up, model_field, "Maintenance")
            elif model_field == "sema_dose":
                sema_dose = answer_string
            elif model_field == "teza_dose":
                teza_dose = answer_string
            elif model_field == "medication":
                metadata_medication = answer_string
                setattr(virtual_follow_up, model_field, answer_string)
            elif model_field == "combo_medication":
                combo_value = COMBO_ANSWER_DICT.get(answer_string)
                if combo_value and combo_value != "Semaglutide":
                    virtual_follow_up.combo_medication = combo_value
            else:
                setattr(virtual_follow_up, model_field, answer_string)

    # if virtual_follow_up.client_record and virtual_follow_up.client_record.orders:
    #     latest_parent_order = max(
    #         (order for order in virtual_follow_up.client_record.orders if order.parent_order_id is None),
    #         key=lambda o: o.order_date,
    #         default=None
    #     )
    #     if latest_parent_order:
    #         if latest_parent_order.created_at and virtual_follow_up.completed_at:
    #             days_diff = (virtual_follow_up.completed_at - latest_parent_order.order_date).days
    #             week_period = days_diff // 28
    #         else:
    #             week_period = 0
    #         initial_doses = [latest_parent_order.initial_dose]
    #         for child_order in latest_parent_order.child_orders:
    #             if child_order.initial_dose is not None:
    #                 initial_doses.append(child_order.initial_dose)
    #         week_period = min(week_period, len(initial_doses) - 1)
    #         setattr(virtual_follow_up, 'medication', latest_parent_order.medication.capitalize())
    #         setattr(virtual_follow_up, 'dose', initial_doses[week_period])
    if sema_dose and metadata_medication.lower() in ["semaglutide", "wegovy", "ozempic"]:
        virtual_follow_up.dose = DOSES_DICT.get(metadata_medication, {}).get(sema_dose, '')
    elif teza_dose and metadata_medication.lower() in ["tirzepatide", "zepbound", "mounjaro"]:
        virtual_follow_up.dose = DOSES_DICT.get(metadata_medication, {}).get(teza_dose, '')

    db.session.commit()
    print(f"Form data updated for form request ID: {virtual_follow_up_id}")

def make_weight_loss_history(virtual_follow_up_id):
    notes = []
    virtual_follow_up = VirtualFollowUp.query.get(virtual_follow_up_id)
    client_record = virtual_follow_up.client_record
    if not client_record:
        return "No Client Found"
    virtual_follow_ups = VirtualFollowUp.query.filter(
    VirtualFollowUp.status == "Reviewed",
    VirtualFollowUp.client_record_id == client_record.id,
    VirtualFollowUp.id != virtual_follow_up_id
    ).order_by(
        desc(VirtualFollowUp.reviewed_at).nullslast()
    ).all()
    for form in virtual_follow_ups:
        if form.combo_medication:
            medication = form.combo_medication
        else:
            medication = form.new_medication if form.new_medication else form.medication
        dose = form.new_dose if form.new_dose else form.dose
        med_info = f"<strong>Medication:</strong> {medication or 'N/A'}"
        dose_info = f"<strong>Dose</strong> {dose or 'N/A'} mg"
        review_date = f"<strong>Review Date:</strong> {form.reviewed_at.strftime('%m/%d/%Y') if form.reviewed_at else 'N/A'}"
        if form.vf_interval_history:
            notes.append(review_date)
            notes.append("<br>")
            notes.append(med_info)
            notes.append("<br>")
            notes.append(dose_info)
            notes.append(form.vf_interval_history)
            notes.append("<br><br>")
    ic_form = FormRequest.query.filter_by(client_record_id=client_record.id, status="Reviewed").order_by(desc(FormRequest.created_at)).first()
    if ic_form and ic_form.ic_hpi:
        notes.append(ic_form.ic_hpi)
    virtual_follow_up.vf_weight_loss_history = '\n'.join(notes)
    db.session.commit()

def assign_pb_session_to_vitual_followup(virtual_follow_up_id):
    virtual_follow_up = VirtualFollowUp.query.get(virtual_follow_up_id)
    form_request_created_at = virtual_follow_up.created_at
    start_date = form_request_created_at - timedelta(days=10)
    end_date = form_request_created_at + timedelta(days=10)
    first_upcoming_session = (
        PbSession.query
        .filter(
            PbSession.client_record_id == virtual_follow_up.client_record_id,
            PbSession.session_date >= start_date,
            PbSession.session_date <= end_date
        )
        .order_by(PbSession.session_date)
        .first()
    )
    print(virtual_follow_up.id)
    if first_upcoming_session and first_upcoming_session.virtual_follow_up_id:
        if not first_upcoming_session.virtual_follow_up.completed == True:
            first_upcoming_session.virtual_follow_up_id = virtual_follow_up.id
            db.session.commit()
    elif first_upcoming_session:
        first_upcoming_session.virtual_follow_up_id = virtual_follow_up.id
        db.session.commit()

def process_form_with_ai_vf(virtual_follow_up_id):
    try:
        virtual_follow_up = VirtualFollowUp.query.get(virtual_follow_up_id)
        if not virtual_follow_up:
            return "No Request Found"

        if not virtual_follow_up.completed:
            return "Form request is not completed yet"

        if virtual_follow_up.ai_processed:
            return "Already processed by AI"

        form_detail = PR_FORMS.get(virtual_follow_up.form_id)
        if form_detail.get('ai_prompt'):
            prompts = form_detail.get('ai_prompt')
        else:
            return "No AI Prompt Found"

        for prompt_detail in prompts:
            column_name = prompt_detail.get('column')
            prompt_name = prompt_detail.get('prompt')
            process_for_prompt(virtual_follow_up, prompt_name, column_name)

        virtual_follow_up.ai_processed = True
        db.session.commit()
        # assign_pb_session_to_form_request(virtual_follow_up_id)
        form_data_filler(virtual_follow_up_id)
        make_weight_loss_history(virtual_follow_up_id)
        sync_payment_plan(virtual_follow_up_id)
    except Exception as e:
        db.session.rollback()
        print(e)
        return None

def process_for_prompt(virtual_follow_up, prompt_name, column_name):
    ai_prompt = AiPrompt.query.filter_by(name=prompt_name).first()
    prompt_template = ChatPromptTemplate.from_messages(
        [
            ("system", f"""{ai_prompt.prompt}"""),
            ("user", "{input}")
        ]
    )
    print(prompt_template)
    model = ChatOpenAI(model=ai_prompt.model)
    parser = StrOutputParser()
    chain = prompt_template | model | parser
    time.sleep(2)
    response = chain.invoke({"input": virtual_follow_up.form_request_data})
    setattr(virtual_follow_up, column_name, response)
    db.session.commit()

def process_prompt_refresh_endpoint(virtual_follow_up, column_name):
    try:
        form_detail = PR_FORMS.get(virtual_follow_up.form_id)
        for prompt in form_detail.get('ai_prompt', []):
            if prompt.get("column") == column_name:
                prompt_name = prompt.get("prompt")
                break

        if prompt_name is None:
            raise ValueError("Prompt name not found in form details")

        process_for_prompt(virtual_follow_up, prompt_name, column_name)

    except Exception as e:
        print(e)
