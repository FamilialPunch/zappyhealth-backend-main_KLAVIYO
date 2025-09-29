import re
from datetime import datetime
from collections import Counter, defaultdict

from app.models import Order, FormRequest
from app.database import db
from app.services import (
    get_order_sheet_client,
    get_zepbound_order_sheet_client,
    get_longevity_order_sheet_client,
    get_session_note,
    create_order_note,
    fetch_tracking_details,
    update_order_note,
    get_insurance_order_sheet_client
)
from app.models.form_request import get_pharmacy_and_dose_dict
from app.helpers.medication_dose_helper import (
    HALLANDALE_DOSES_DICT,
    BOOTHWYN_DOSES_DICT,
    BOOTHWYN_DOSES_DICT_VF,
    NO_PHARMACY,
    STATE_PHARMACY,
    TIRZEPATIDE_UNITS_MAPPING,
    SEMAGLUTIDE_UNITS_MAPPING,
    ABSOLUTE_RX_DOSES_DICT,
    TIRZEPATIDE_17MG_MESSAGE,
    longevity_dict,
    LIRAGLUTIDE_H,
    HALLANDALE_STATES
)

def generate_liraglutide_instructions(initial_dose, goals=None):
    liraglutide_schedule = {
        0.6: [0.6, 1.2, 1.8, 2.4, 3],
        1.2: [1.2, 1.8, 2.4, 3],
        1.8: [1.8, 2.4, 3],
        2.4: [2.4, 3],
        3: [3]
    }
    dose = float(initial_dose)
    if dose.is_integer():
        dose = int(dose)
    key = f"{dose:.1f}" if not isinstance(dose, int) else str(dose)
    if key not in LIRAGLUTIDE_H:
        raise ValueError(f"Invalid initial dose: {dose}")
    goal_text = goals.strip().lower() if goals else ""
    if goal_text == "maintenance":
        schedule = [dose]
    else:
        schedule = liraglutide_schedule.get(dose, [dose])
    instructions = "<strong>LIRAGLUTIDE - Injection Instructions (Subcutaneous, Once Daily)</strong>\n<ul>"
    for i, val in enumerate(schedule):
        week = f"Week {i+1}"
        key = f"{val:.1f}" if not isinstance(val, int) else str(val)
        units = LIRAGLUTIDE_H[key]['units']
        if i == len(schedule) - 1:
            week += " &amp; onward (maintenance)" if val == 3 else " &amp; onward"
        if val == 3:
            instructions += f"<li><strong>{week}:</strong> {val} mg <strong>({units} units)</strong>. This is the MAX dose. Do NOT exceed {val} mg ({units} units) daily.</li>\n"
        else:
            instructions += f"<li><strong>{week}:</strong> {val} mg <strong>({units} units)</strong></li>\n"
    return instructions

def vials_description(orders, orig_medication):
    dose_groups = defaultdict(list)
    print("orders", orders)
    for order in orders:
        dose = order['dose']
        dose_groups[dose].append(order)
    formatted_parts = []
    tirzepatide_17_mg = None
    for dose, vial_list in dose_groups.items():
        print("vial_list", vial_list)
        vial_count = len(vial_list)
        units = vial_list[0]['units']
        medication = vial_list[0].get('medication', orig_medication)
        concentration = vial_list[0]['concentration']
        vial_size = vial_list[0]['vial_size']
        total_quantity = sum(int(vial['quantity']) for vial in vial_list)
        if dose == 17:
            tirzepatide_17_mg = True

        if total_quantity > 1:
            formatted_parts.append(f"{vial_count} orders of {medication} <b>{dose} mg</b>.")# Each order includes: {medication} ({concentration}, <b>{quantity} vials of {vial_size} mL</b>)")
        else:
            formatted_parts.append(f"{vial_count} order of {medication} <b>{dose} mg</b>.")# Each order includes: {medication} ({concentration}, <b>{vial_size} mL</b>)")

    if tirzepatide_17_mg:
        return '<br>'.join(formatted_parts) + "<br><br><b><i>Medication color may appear red due to additives such as Vitamin B12(Methylcobalamin).</i></b>" + TIRZEPATIDE_17MG_MESSAGE
    elif orig_medication.lower() == "tirzepatide-methylcobalamin":
        return '<br>'.join(formatted_parts) + "<br><br><b><i>Medication color may appear red due to additives such as Vitamin B12(Methylcobalamin).</i></b>"
    else:
        return '<br>'.join(formatted_parts) # ', '.join(formatted_parts[:-1]) + ' and ' + formatted_parts[-1] if len(formatted_parts) > 1 else formatted_parts[0]

def add_order_notes_for_vf(main_order, orders, goals=None, orders_type=False):
    medication = main_order.medication
    order_date = main_order.order_date
    vial_size = main_order.vial_size
    initial_dose = main_order.initial_dose
    units = main_order.units
    pharmacy = main_order.pharmacy
    client_record_id = main_order.client_record_id
    if initial_dose.is_integer():
         initial_dose = int(initial_dose)

    if pharmacy == 'Hallandale':
        DOSES_DICT = HALLANDALE_DOSES_DICT
    elif pharmacy == 'Lilly Direct' or pharmacy == 'Novocare':
        DOSES_DICT = BOOTHWYN_DOSES_DICT
    elif pharmacy == 'Boothwyn':
        DOSES_DICT = BOOTHWYN_DOSES_DICT_VF
    elif pharmacy == 'AbsoluteRx':
        DOSES_DICT = ABSOLUTE_RX_DOSES_DICT
    else:
        DOSES_DICT = NO_PHARMACY

    if not orders_type:
        quantity = DOSES_DICT.get(medication, {}).get(str(initial_dose), {}).get('quantity', None)
        if int(quantity) > 1:
            vial_size = f"{quantity} vials of {vial_size}"

    replacements = {
        'order_date': order_date.strftime("%Y-%m-%d"),
        'medication': medication,
        'vial_size': vial_size,
        'initial_dose': initial_dose,
        'units': units,
        'pharmacy': main_order.pharmacy,
        'order_vials': vials_description(orders, medication)
    }
    if orders_type:
        template = get_session_note("680253bb784467b4924b8dde")
        html_template = template.get('content', [])[0].get('htmlContent')
        if goals:
            replacements['plan'] = f"Month to month {goals}"
        else:
            replacements['plan'] = "Month to month"
        output = []
        longevity_order_instruction = []
        if len(orders) > 3:
            number_of_ins = 3
        else:
            number_of_ins = len(orders)

        for i in range(number_of_ins):
            vial = orders[i]
            month = i + 1
            vial_size = vial['vial_size']
            units = vial['units']
            dose = vial['dose']
            if vial.get('medication'):
                medication = vial.get('medication')
            else:
                medication = main_order.medication

            if medication.lower() == 'nad+':
                directions = f"Inject 50 mg (50 units) subcutaneously twice weekly using an insulin syringe for 4 weeks. If tolerated, you may increase to {dose} mg ({units} units) twice weekly at week 5."
                unit_type = "ml"
            elif medication.lower() == 'glutathione':
                directions = f"Inject {dose} mg ({units} units) subcutaneously twice weekly."
                unit_type = "ml"
            elif medication.lower() == 'sermorelin':
                directions = f"Inject {dose} mg ({units} units) subcutaneously at bedtime, 5 nights/week."
                unit_type = "ml"
            elif medication.lower() == 'nad+ nasal spray':
                directions = f"{units} spray per nostril daily."
                unit_type = "bottle"
            month_str = f"""<p><strong>{medication}</strong>: Vial size: <strong>{vial_size}</strong> {unit_type}</p>"""
            longevity_order_str = f"""<p><strong>{medication}</strong>: {directions}</p>"""
            output.append(month_str)
            longevity_order_instruction.append(longevity_order_str)
        replacements['longevity_orders'] = ''.join(output)
        replacements['longevity_order_instructions'] = ''.join(longevity_order_instruction)
    else:
        template = get_session_note("68223cb4a4717064eaea7594")
        html_template = template.get('content', [])[0].get('htmlContent')
        replacements['plan'] = 'Month to month'
        if medication.lower() == "liraglutide":
            replacements['detailed_directions'] = generate_liraglutide_instructions(initial_dose)
        else:
            replacements['detailed_directions'] = f"Instructions: Please inject {units} units subcutaneously weekly. This is the number you see on the syringe (See image below)."

    for key, value in replacements.items():
        html_template = html_template.replace(f'{{{key}}}', str(value))

    consultant_id = template.get('consultant', '').get('id', None)
    content = template.get('content', [])[0]
    content['htmlContent'] = html_template
    status, note_id = create_order_note(consultant_id, [content], client_record_id, template)
    if status and note_id:
        print(f"Order note added successfully --> {note_id}")
        return status, note_id
    else:
        print('Failed to create order not')
        return False, ''

def add_order_notes(main_order, orders, plan_duration, form_request = None, is_update = None, orders_type = False):
    medication = main_order.medication
    order_date = main_order.order_date
    vial_size = main_order.vial_size
    initial_dose = main_order.initial_dose
    units = main_order.units
    client_record_id = main_order.client_record_id
    pharmacy = main_order.pharmacy

    if form_request:
        goals = form_request.goals
        form_id = form_request.form_id
        if form_id in ['67d138817568c354bc68be83', '67d139407568c354bc68c1b0']:
            if pharmacy == 'Hallandale':
                DOSES_DICT = HALLANDALE_DOSES_DICT
            # elif pharmacy == 'Boothwyn':
            #     DOSES_DICT = BOOTHWYN_DOSES_DICT
            elif pharmacy == "AbsoluteRx":
                DOSES_DICT = ABSOLUTE_RX_DOSES_DICT
            else:
                DOSES_DICT = NO_PHARMACY
        else:
            if pharmacy == 'Hallandale':
                DOSES_DICT = HALLANDALE_DOSES_DICT
            # elif pharmacy == 'Boothwyn' or pharmacy == 'Lilly Direct' or pharmacy == 'Novocare':
            elif pharmacy == 'Lilly Direct' or pharmacy == 'Novocare':
                DOSES_DICT = BOOTHWYN_DOSES_DICT
            elif pharmacy == "AbsoluteRx":
                DOSES_DICT = ABSOLUTE_RX_DOSES_DICT
            else:
                DOSES_DICT = NO_PHARMACY
    else:
        goals = main_order.goals
        if pharmacy == 'Hallandale':
            DOSES_DICT = HALLANDALE_DOSES_DICT
        # elif pharmacy == 'Boothwyn' and main_order.order_source == 'System Generated - Manual':
        #     DOSES_DICT = BOOTHWYN_DOSES_DICT_VF
        # elif pharmacy == 'Boothwyn' or pharmacy == 'Lilly Direct' or pharmacy == 'Novocare':
        elif pharmacy == 'Lilly Direct' or pharmacy == 'Novocare':
            DOSES_DICT = BOOTHWYN_DOSES_DICT
        elif pharmacy == "AbsoluteRx":
            DOSES_DICT = ABSOLUTE_RX_DOSES_DICT
        else:
            DOSES_DICT = NO_PHARMACY

    if initial_dose.is_integer():
        initial_dose = int(initial_dose)

    if not orders_type:
        quantity = DOSES_DICT.get(medication, {}).get(str(initial_dose), {}).get('quantity', None)
        if int(quantity) > 1:
            vial_size = f"{quantity} vials of {vial_size}"

    # if medication == "Tirzepatide" and pharmacy == "AbsoluteRx":
    #     medication = "Tirzepatide/ Methylcobalamin"

    replacements = {
        'order_date': order_date.strftime("%Y-%m-%d"),
        'medication': medication,
        'vial_size': vial_size,
        'initial_dose': initial_dose,
        'units': units,
        'pharmacy': main_order.pharmacy,
        'order_vials': vials_description(orders, medication)
    }

    if orders_type:
        template = get_session_note("680253bb784467b4924b8dde")
        html_template = template.get('content', [])[0].get('htmlContent')
        if goals:
            replacements['plan'] = f"{plan_duration} month {goals}"
        else:
            replacements['plan'] = f"{plan_duration} month"
        output = []
        longevity_order_instruction = []

        if len(orders) > 3:
            number_of_ins = 3
        else:
            number_of_ins = len(orders)

        for i in range(number_of_ins):
            vial = orders[i]
            month = i + 1
            vial_size = vial['vial_size']
            units = vial['units']
            dose = vial['dose']

            if vial.get('medication'):
                medication = vial.get('medication')
            else:
                medication = main_order.medication

            if medication.lower() == 'nad+':
                directions = f"Inject 50 mg (50 units) subcutaneously twice weekly using an insulin syringe for 4 weeks. If tolerated, you may increase to {dose} mg ({units} units) twice weekly at week 5."
                unit_type = "ml"
            elif medication.lower() == 'glutathione':
                directions = f"Inject {dose} mg ({units} units) subcutaneously twice weekly."
                unit_type = "ml"
            elif medication.lower() == 'sermorelin':
                directions = f"Inject {dose} mg ({units} units) subcutaneously at bedtime, 5 nights/week."
                unit_type = "ml"
            elif medication.lower() == 'nad+ nasal spray':
                directions = f"{units} spray per nostril daily."
                unit_type = "bottle"

            month_str = f"""<p><strong>{medication}</strong>: Vial size: <strong>{vial_size}</strong> {unit_type}</p>"""
            longevity_order_str = f"""<p><strong>{medication}</strong>: {directions}</p>"""
            output.append(month_str)
            longevity_order_instruction.append(longevity_order_str)
        replacements['longevity_orders'] = ''.join(output)
        replacements['longevity_order_instructions'] = ''.join(longevity_order_instruction)
    elif plan_duration > 1:
        template = get_session_note("672b24d3c12ad393e40ce443")
        html_template = template.get('content', [])[0].get('htmlContent')
        replacements['plan'] = f"{plan_duration} month {goals}"
        output = []
        if medication.lower() == "liraglutide":
            replacements['monthy_instructions'] = generate_liraglutide_instructions(initial_dose, goals)
        else:
            if len(orders) == 2:
                number_of_ins = 2
            else:
                number_of_ins = 3

            for i in range(number_of_ins):
                vial = orders[i]
                month = i + 1
                vial_size = vial['vial_size']
                units = vial['units']
                month_str = f"""<p><strong>Month {month}:</strong></p><p>Use the vial marked as <strong>{vial_size} ml</strong></p><p>Administer <strong>{units}</strong> units once weekly (every 7 days).</p><br>"""
                output.append(month_str)
            replacements['monthy_instructions'] = ''.join(output)
    else:
        template = get_session_note("68223cb4a4717064eaea7594")
        html_template = template.get('content', [])[0].get('htmlContent')
        replacements['plan'] = 'Month to months'
        if medication.lower() == "liraglutide":
            replacements['detailed_directions'] = generate_liraglutide_instructions(initial_dose, goals)
        else:
            replacements['detailed_directions'] = f"Instructions: Please inject {units} units subcutaneously weekly. This is the number you see on the syringe (See image below)."

    for key, value in replacements.items():
        html_template = html_template.replace(f'{{{key}}}', str(value))

    consultant_id = template.get('consultant', '').get('id', None)
    content = template.get('content', [])[0]
    content['htmlContent'] = html_template
    if is_update:
        status, note_id = update_order_note(consultant_id, [content], client_record_id, template, form_request)
    else:
        status, note_id = create_order_note(consultant_id, [content], client_record_id, template)
    if status and note_id:
        if form_request:
            form_request.order_note_id = note_id
            form_request.has_order_note = True
        main_order.order_note_id = note_id
        db.session.commit()

def get_allergies_of_client(client_record):
    form_request = FormRequest.query.filter_by(
        client_record_id=client_record.id,
        form_id="67d135d17568c354bc68b70d",
        status="Reviewed"
    ).first()
    if not form_request or not form_request.form_request_data:
        return ""
    questionnaire = (
        form_request.form_request_data
        .get("completedForm", {})
        .get("answers", [])
    )
    answer_string = ""
    for answer in questionnaire:
        question_title = (
            answer.get("question", {}).get("title")
            if answer.get("question") else None
        )
        if question_title == "Medication Allergies:":
            if "answers" in answer and answer["answers"]:
                answer_string = ', '.join(answer["answers"])
            elif "answer" in answer:
                answer_string = answer["answer"]
    return answer_string

def add_order_in_pharmacy_sheet(main_order, orders, order_type):
    longevity_order, zepbound_order = False, False
    medication = main_order.medication.lower()
    client_record = main_order.client_record

    if medication in ['nad+', 'nad+ nasal spray', 'glutathione', 'sermorelin']:
        client, headers = get_longevity_order_sheet_client()
        if main_order.form_request:
            medication = main_order.form_request.medication

        details = [f"Med: {main_order.medication} - {main_order.initial_dose} Mg"]
        for child_order in main_order.child_orders.all():
           details.append(f"Med: {child_order.medication} - {child_order.initial_dose} Mg")
        longevity_order = True
    elif medication == 'zepbound':
        if client_record.insurance:
            client, headers = get_insurance_order_sheet_client()
        else:
            client, headers = get_zepbound_order_sheet_client()
        zepbound_order = True
        pharmacy_name = "LillyDirect Self Pay Pharmacy Solutions"
    elif medication == 'wegovy':
        if client_record.insurance:
            client, headers = get_insurance_order_sheet_client()
        else:
            client, headers = get_zepbound_order_sheet_client()
        zepbound_order = True
        pharmacy_name = "Novocare"
    else:
        client, headers = get_order_sheet_client()

    client_address = {}
    if client_record.profile and client_record.profile.get('address', False):
        address = client_record.profile.get('address')
        street = address.get('street', '')
        unit = address.get('unit', '')
        address_line_1 = f"{street} {unit}".strip()
        client_address = {
            "city": address.get('locality', ''),
            "state": address.get('region', ''),
            "address_line_1": address_line_1,
            "address_line_2": unit if unit else '',
            "zip": address.get('postalCode', ''),
        }
        print(client_address)

    current_datetime = datetime.now()
    formatted_datetime = current_datetime.strftime("%m/%d/%Y %H:%M")

    pharmacy = main_order.pharmacy
    if pharmacy and pharmacy in ('red rock', 'Red rock', 'Red Rock') and ' ' in pharmacy:
        pharmacy = pharmacy.replace(' ', '').lower()

    if longevity_order:
        row = {
            'DATE OF ORDER': main_order.order_date.strftime("%m/%d/%Y"),
            'TIME OF ORDER': main_order.order_date.strftime("%m/%d/%Y %H:%M:%S"),
            'DATE OF RX': main_order.order_date.strftime("%m/%d/%Y"),
            'Pharmacy': pharmacy,
            'FIRST NAME': client_record.first_name,
            'LAST NAME': client_record.last_name,
            'ADDRESS LINE 1': client_address.get('address_line_1'),
            'ADDRESS LINE 2': client_address.get('address_line_2'),
            'CITY': client_address.get('city'),
            'STATE': client_address.get('state'),
            'ZIP': client_address.get('zip'),
            'Gender': client_record.profile.get('genderIdentity')[0].lower() if client_record.profile.get('genderIdentity', None) else '',
            'DOB': client_record.profile.get('dayOfBirth'),
            'TELEPHONE': client_record.mobile_phone,
            'EMAIL ADDRESS': client_record.email,
            'PRESCRIBING PHYSICIAN': 'DR. MICHEL CHOUEIRI',
            'NAME OF PlAN': medication,
            'ORDER DETAILS': ', '.join(details),
            'DOSE': main_order.initial_dose,
            'INSTRUCTIONS': f"INJECT {main_order.units}  UNITS WEEKLY" if main_order.units else "N/A",
            'TRACKING': '',
            'FEDEX STATUS': '',
            'STATUS': 'Pending',
            'Tracking Number Bot Status': "",
            'Order finalized ': "",
            'Order Placed Email sent?': "",
            'Order Placed Time [BOT]': ""
        }
    elif zepbound_order:
        allergies = get_allergies_of_client(client_record)
        row = {
            'DATE OF ORDER': main_order.order_date.strftime("%m/%d/%Y"),
            'TIME OF ORDER': main_order.order_date.strftime("%m/%d/%Y %H:%M:%S"),
            'DATE OF RX': main_order.order_date.strftime("%m/%d/%Y"),
            'Pharmacy': pharmacy_name,
            'FIRST NAME': client_record.first_name,
            'LAST NAME': client_record.last_name,
            'ADDRESS LINE 1': client_address.get('address_line_1'),
            'ADDRESS LINE 2': client_address.get('address_line_2'),
            'CITY': client_address.get('city'),
            'STATE': client_address.get('state'),
            'ZIP': client_address.get('zip'),
            'Gender': client_record.profile.get('genderIdentity')[0].lower() if client_record.profile.get('genderIdentity', None) else '',
            'DOB': client_record.profile.get('dayOfBirth'),
            'TELEPHONE': client_record.mobile_phone,
            'EMAIL ADDRESS': client_record.email,
            'Allergies': allergies,
            'PRESCRIBING PHYSICIAN': 'DR. MICHEL CHOUEIRI',
            'NAME OF MEDICATION': medication.capitalize(),
            'DOSE': main_order.initial_dose,
            'INSTRUCTIONS': f"INJECT {main_order.units}  UNITS WEEKLY" if main_order.units else "N/A",
            'TRACKING': '',
            'FEDEX STATUS': '',
            'STATUS': 'Pending',
            'Tracking Number Bot Status': "",
            'Order finalized ': "",
            'Order Placed Email sent?': "",
            'Order Placed Time [BOT]': ""
        }
    else:
        row = {
            'DATE OF ORDER': main_order.order_date.strftime("%m/%d/%Y"),
            'TIME OF ORDER': main_order.order_date.strftime("%m/%d/%Y %H:%M:%S"),
            'DATE OF RX': main_order.order_date.strftime("%m/%d/%Y"),
            'Pharmacy': pharmacy,
            'Hallandale portal updated': "",
            'FIRST NAME': client_record.first_name,
            'LAST NAME': client_record.last_name,
            'ADDRESS LINE 1': client_address.get('address_line_1'),
            'ADDRESS LINE 2': client_address.get('address_line_2'),
            'CITY': client_address.get('city'),
            'STATE': client_address.get('state'),
            'ZIP': client_address.get('zip'),
            'Gender': client_record.profile.get('genderIdentity')[0].lower() if client_record.profile.get('genderIdentity', None) else '',
            'DOB': client_record.profile.get('dayOfBirth'),
            'TELEPHONE': client_record.mobile_phone,
            'EMAIL ADDRESS': client_record.email,
            'PRESCRIBING PHYSICIAN': 'DR. MICHEL CHOUEIRI',
            'NAME OF MEDICATION': medication.capitalize(),
            'INSTRUCTIONS': f"INJECT {main_order.units}  UNITS WEEKLY" if main_order.units else "N/A",
            'SEMA - 0.25MG': "",
            'SEMA - 0.5MG': "",
            'SEMA - 1MG': "",
            'SEMA - 1.7MG': "",
            'SEMA - 2.4MG': "",
            'TIRZEP - 2.5MG': "",
            'TIRZEP - 5MG': "",
            'TIRZEP - 7.5MG': "",
            'TIRZEP - 10MG': "",
            'TIRZEP - 12.5MG': "",
            'TIRZEP - 15MG': "",
            'TIRZEP NAD+ - 2.125MG': "",
            'TIRZEP NAD+ - 4.25MG': "",
            'TIRZEP NAD+ - 6.375MG': "",
            'TIRZEP NAD+ - 8.5MG': "",
            'TIRZEP NAD+ - 12.75MG': "",
            'TIRZEP GLY - 2.125MG': "",
            'TIRZEP GLY - 4.25MG': "",
            'TIRZEP GLY - 6.375MG': "",
            'TIRZEP GLY - 8.5MG': "",
            'TIRZEP GLY - 12.75MG': "",
            'TIRZEP Methylcobalamin - 4.25MG': "",
            'TIRZEP Methylcobalamin - 8.5MG': "",
            'TIRZEP Methylcobalamin - 12.75MG': "",
            'TIRZEP Methylcobalamin - 17MG': "",
            'TOTAL VIALS ORDERED': len(orders),
            'TOTAL COST': '',
            'REFILLS?': '',
            'COMPANY': 'ZAPPY HEALTH',
            'NOTES': order_type,
            'TRACKING': '',
            'FEDEX STATUS': '',
            'STATUS': 'Pending',
            'Manual Order Bot Status': f"Zappy Admin Order Bot - {formatted_datetime}",
            'UPS STATUS': 'Pending',
            'Order note changed': "",
            'Patient Information Added': "",
            'Order placed': "",
            'Order Bot Error': "",
            'Tracking Number Bot Status': "",
            'Order finalized ': "",
            'Order Placed Email sent?': "",
            'Order Placed Time [BOT]': ""
        }
        for order in orders:
            dose = str(order['dose'])
            units = order['units']

            if (dose in NO_PHARMACY['Tirzepatide-Glycine']) and medication == "tirzepatide-glycine":
                medication_key = f"TIRZEP GLY - {dose}MG"
                if medication_key in row:
                    row[medication_key] = (row.get(medication_key) or 0) + 1
                else:
                    row[medication_key] = 1
            elif dose in NO_PHARMACY['Tirzepatide-Methylcobalamin'] and medication == "tirzepatide-methylcobalamin":
                medication_key = f"TIRZEP Methylcobalamin - {dose}MG"
                if medication_key in row:
                    row[medication_key] = (row.get(medication_key) or 0) + 1
                else:
                    row[medication_key] = 1
            elif dose in NO_PHARMACY['Tirzepatide-NAD+']:
                medication_key = f"TIRZEP NAD+ - {dose}MG"
                if medication_key in row:
                    row[medication_key] = (row.get(medication_key) or 0) + 1
                else:
                    row[medication_key] = 1
            elif dose in NO_PHARMACY['Semaglutide']:
                medication_key = f"SEMA - {dose}MG"
                if medication_key in row:
                    row[medication_key] = (row.get(medication_key) or 0) + 1
                else:
                    row[medication_key] = 1
            elif dose in NO_PHARMACY['Tirzepatide']:
                medication_key = f"TIRZEP - {dose}MG"
                if medication_key in row:
                    row[medication_key] = (row.get(medication_key) or 0) + 1
                else:
                    row[medication_key] = 1


    values_array = list(row.values())
    if client.append_row(values_array):
        main_order.added_to_sheet = True
        for order in main_order.child_orders:
            order.added_to_sheet = True
        db.session.commit()

def prepare_orders_dict(form_request, plan_duration, pharmacy):
    orders = []
    medication = form_request.medication
    initial_dose = float(form_request.dose)
    goals = form_request.goals
    pharmacy, DOSES_DICT, is_extended = get_pharmacy_and_dose_dict(form_request)

    if is_extended:
        medication_dict = DOSES_DICT.get(medication, {})
        dose_keys = sorted([float(k) for k in medication_dict.keys()])
        filtered_doses = [dose for dose in dose_keys if dose >= initial_dose]
        if not filtered_doses:
            filtered_doses = [min(dose_keys)] if dose_keys else [initial_dose]

        escalation_doses = filtered_doses[:plan_duration]

        # if plan_duration == 6 and medication == "Semaglutide" and initial_dose in [0.25, 0.5]:
        #     while len(escalation_doses) < (plan_duration - 1):
        #         escalation_doses.append(escalation_doses[-1])
        # else:
        #     while len(escalation_doses) < plan_duration:
        #         escalation_doses.append(escalation_doses[-1])

        while len(escalation_doses) < plan_duration:
            escalation_doses.append(escalation_doses[-1])

        initial_dose = int(initial_dose) if initial_dose.is_integer() else initial_dose
        options = medication_dict.get(str(initial_dose), {}).get(str(plan_duration), [])

        for index, option in enumerate(options):
            dose = escalation_doses[index]
            dose = int(dose) if dose.is_integer() else dose
            if medication == "Tirzepatide":
                units = TIRZEPATIDE_UNITS_MAPPING.get(str(dose), '')
            else:
                units = SEMAGLUTIDE_UNITS_MAPPING.get(str(dose), '')

            order = {
                "dose": dose,
                "units": units,
                "quantity": option.get("quantity"),
                "vial_size": option.get("vial_size"),
                "concentration": '5 MG/ 0.5 ML'
            }
            orders.append(order)
    else:
        medication_doses = sorted(
            ((float(dose), details) for dose, details in DOSES_DICT.get(medication, {}).items())
        )
        filtered_doses = [
            (dose, details) for dose, details in medication_doses if dose >= initial_dose
        ]
        if not filtered_doses:
            filtered_doses = [(min(medication_doses)[0], min(medication_doses)[1])]
        if goals == "Escalation":
            for i in range(plan_duration):
                dose, details = filtered_doses[i] if i < len(filtered_doses) else filtered_doses[-1]
                if dose.is_integer():
                    dose = int(dose)
                orders.append({
                    "sku": details.get('sku'),
                    "dose": dose,
                    "units": details.get('units'),
                    "vial_size": details.get('vial_size'),
                    "concentration": details.get('concentration'),
                    "quantity": details.get('quantity')
                })
        elif goals == "Maintenance":
            dose, details = filtered_doses[0]
            if dose.is_integer():
                dose = int(dose)
            orders = [{
                "sku": details.get('sku'),
                "dose": dose,
                "units": details.get('units'),
                "vial_size": details.get('vial_size'),
                "concentration": details.get('concentration'),
                "quantity": details.get('quantity')
            }] * plan_duration
        else:
            dose, details = filtered_doses[0]
            if dose.is_integer():
                dose = int(dose)
            orders = [{
                "sku": details.get('sku'),
                "dose": dose,
                "units": details.get('units'),
                "vial_size": details.get('vial_size'),
                "concentration": details.get('concentration'),
                "quantity": details.get('quantity')
            }]
    return orders

def get_pharmacy_by_state(client_record, medication, plan_duration):
    state = client_record.profile.get('address', {}).get('region', None) if client_record.profile else None
    medication = medication.lower()

    if (
        medication == "semaglutide"
        and plan_duration == 9
        and state in HALLANDALE_STATES
    ):
        return "Hallandale"

    if medication in ["semaglutide", "tirzepatide-methylcobalamin", "semaglutide-methylcobalamin"] and (state not in ["VA", "AL"]):
        return "AbsoluteRx"

    if medication == "zepbound":
        return "Lilly Direct"
    if medication == "wegovy":
        return "Novocare"
    if medication == "liraglutide":
        return "Hallandale"
    if state:
        for pharmacy, states in STATE_PHARMACY.items():
            if state in states:
                return pharmacy if pharmacy else ''
    return ''

def generate_orders(form_request, plan_duration, order_date, new_order):
    from app.workers.jobs.google_sheet_job import update_ic_sheet_worker
    from app.services import placed_client_order
    pharmacy, pharmacy_dict, is_extended = get_pharmacy_and_dose_dict(form_request)
    medication = form_request.medication
    orders, orders_type = longevity_dict(medication, form_request.client_record, form_request.dose)

    if not orders:
        orders_type = False
        orders = prepare_orders_dict(form_request, plan_duration, pharmacy)
        initial_dose = float(form_request.dose)

    main_order = Order(
        client_record_id=form_request.client_record_id,
        order_date=order_date,
        vial_size=orders[0].get("vial_size", None),
        initial_dose=float(orders[0].get("dose")),
        tracking_number=None,
        status="Pending",
        pharmacy=pharmacy,
        shipping_carrier=None,
        medication=orders[0].get("medication", medication),
        units=orders[0].get("units"),
        order_source="System Generated - IC",
        quantity=orders[0].get("quantity", None),
        plan_duration=plan_duration
    )
    db.session.add(main_order)
    db.session.commit()
    for item in orders[1:]:
        child_order = Order(
            client_record_id=form_request.client_record_id,
            order_date=order_date,
            vial_size=item.get("vial_size", None),
            initial_dose=float(item.get("dose")),
            tracking_number=None,
            status="Pending",
            pharmacy=pharmacy,
            shipping_carrier=None,
            medication=item.get("medication", medication),
            units=item.get("units"),
            order_source="System Generated - IC",
            quantity=item.get("quantity", None),
            plan_duration=plan_duration,
            parent_order_id=main_order.id
        )
        db.session.add(child_order)

        if main_order.reference_order_ids is None:
            main_order.reference_order_ids = []
        main_order.reference_order_ids.append(child_order.id)
        db.session.commit()
    update_ic_sheet_worker.apply_async(args=[form_request.id, 'Order', 'has_order'])

    ## Turned off sheet trigger will run by ourself.
    # placed_client_order(form_request, main_order)
    # add_order_in_pharmacy_sheet(main_order, orders, 'IcOrder')
    if pharmacy and new_order:
        add_order_notes(main_order, orders, plan_duration, form_request, None, orders_type)
    else:
        add_order_notes(main_order, orders, plan_duration, form_request, True, orders_type)
    main_order.form_request_id = form_request.id
    main_order.goals = form_request.goals
    db.session.commit()
    return main_order, orders

def add_order_notes_for_automation(medication, order_date, client_record_id, orders_dict):
    medication_dose = DOSES_DICT.get(medication, {})
    orders = []
    for item in orders_dict:
        for _ in range(item["vial_qty"]):
            orders.append({"dose": item["dose"], "vial_size": (item["dose"]*4), "units": medication_dose.get(str(item["dose"]), 'N/A')})

    dose = orders[0].get('dose', 'N/A')
    vial_size = orders[0].get('vial_size', 'N/A')
    units = orders[0].get('units', 'N/A')
    plan_duration = len(orders)
    replacements = {
        'order_date': order_date,
        'medication': medication,
        'vial_size': vial_size,
        'initial_dose': dose,
        'units': units
    }
    if plan_duration > 1:
        template = get_session_note("672b24d3c12ad393e40ce443")
        html_template = template.get('content', [])[0].get('htmlContent')
        replacements['plan'] = f"{plan_duration} month"
        vial_sizes = [vial['vial_size'] for vial in orders]
        vial_counts = Counter(vial_sizes)
        formatted_parts = []
        for vial_size, count in vial_counts.items():
            if count == 1:
                formatted_parts.append(f"{count} Vial marked as {float(vial_size)/4} mg (Total content per vial: {int(vial_size)} mg, with 4 injections of {float(vial_size)/4} mg each)")
            else:
                formatted_parts.append(f"{count} Vials marked as {float(vial_size)/4} mg (Total content per vial: {int(vial_size)} mg, with 4 injections of {float(vial_size)/4} mg each)")
        replacements['order_vials'] = ', '.join(formatted_parts[:-1]) + ' and ' + formatted_parts[-1] if len(formatted_parts) > 1 else formatted_parts[0]
        output = []
        for i in range(3):
            vial = orders[i]
            month = i + 1
            vial_size = vial['vial_size']
            units =  vial['units']
            month_str = f"""<p><strong>Month {month}:</strong></p><p>Use the vial marked as <strong>{float(vial_size)/4} mg</strong></p><p>Administer <strong>{units}</strong> units once weekly (every 7 days).</p><br>"""
            output.append(month_str)
        replacements['monthy_instructions'] = ''.join(output)
    else:
        template = get_session_note("672b247bc12ad393e40ce33d")
        html_template = template.get('content', [])[0].get('htmlContent')
        replacements['plan'] = 'Month to month'
    for key, value in replacements.items():
        html_template = html_template.replace(f'{{{key}}}', str(value))

    consultant_id = template.get('consultant', '').get('id', None)
    content = template.get('content', [])[0]
    content['htmlContent'] = html_template
    create_order_note(consultant_id, [content], client_record_id, template)

def is_ups_tracking_number(tracking_number):
    """
    Validates if the given string is a valid UPS tracking number.
    UPS tracking numbers are typically:
    - 18 characters, starting with "1Z", containing only alphanumeric characters.
    - 12 digits for older numeric-only formats.
    :param tracking_number: The tracking number to validate.
    :return: The tracking number if valid, an empty string otherwise.
    """
    tracking_number = str(tracking_number)
    if not tracking_number:
        return ''

    # Standard 18-character "1Z" format
    if len(tracking_number) == 18 and tracking_number.startswith("1Z"):
        if re.match(r'^1Z[A-Za-z0-9]{16}$', tracking_number):
            return tracking_number

    if len(tracking_number) == 12 and tracking_number.isdigit():
        return tracking_number

    # If none of the formats match, return an empty string
    return ''

def update_ups_status():
    start_date = datetime(2024, 10, 1)  # 1st October 2024
    end_date = datetime.now()
    count = 0
    orders = Order.query.filter(
        Order.order_date >= start_date,
        Order.order_date <= end_date,
        Order.tracking_number != None,
        Order.tracking_number != '',
        Order.parent_order_id.is_(None)
    ).all()
    for order in orders:
        count = count + 1
        print(f"Count --> {count}")
        print(order.tracking_number)
        tracking_number = is_ups_tracking_number(order.tracking_number)
        if tracking_number:
            data = fetch_tracking_details(tracking_number)
            if data:
                shipment = data['trackResponse']['shipment'][0]
                if shipment and shipment.get('package', False):
                    package = shipment['package'][0]
                    tracking_number = package['trackingNumber']
                    current_status = package['currentStatus']['description']
                    current_status_code = package['currentStatus']['code']
                    origin_address = package['packageAddress'][0]['address']
                    destination_address = package['packageAddress'][1]['address']
                    weight = package['weight']['weight']
                    dimensions = package['dimension']
                    print(f"Tracking Number: {tracking_number}")
                    print(f"Current Status: {current_status} (Code: {current_status_code})")
                    print(f"Origin Address: {origin_address['city']}, {origin_address['country']}")
                    print(f"Destination Address: {destination_address['city']}, {destination_address['country']}")
                    print(f"Weight: {weight} {package['weight']['unitOfMeasurement']}")
                    print(f"Dimensions: {dimensions['height']}x{dimensions['length']}x{dimensions['width']} {dimensions['unitOfDimension']}")

                    order.ups_status = current_status
                    order.status = current_status
                    db.session.commit()
                    print("Status and Ups Status updated.")
                else:
                    print("Not able to found data for order")
            else:
                print("Not able to found data for order")
