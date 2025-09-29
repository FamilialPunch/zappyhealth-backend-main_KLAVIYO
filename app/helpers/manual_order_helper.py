from app.models import Order
from app.database import db
from app.helpers.order_helper import (
    add_order_in_pharmacy_sheet,
    get_pharmacy_by_state,
    add_order_notes
)
from app.helpers.medication_dose_helper import (
    TIRZEPATIDE_UNITS_MAPPING,
    SEMAGLUTIDE_UNITS_MAPPING,
    HALLANDALE_DOSES_DICT_E,
    HALLANDALE_DOSES_DICT,
    BOOTHWYN_DOSES_DICT,
    BOOTHWYN_DOSES_DICT_VF,
    ABSOLUTE_RX_DOSES_DICT,
    NO_PHARMACY,
    PLAN_MAP,
    longevity_dict
)
from datetime import datetime
from collections import Counter, defaultdict


def prepare_manual_orders_dict_boothwyn(medication, initial_dose, plan_duration, goals, pharmacy, source = None) :
    orders = []
    initial_dose = float(initial_dose)

    if pharmacy == 'Hallandale' and medication == "Liraglutide":
        DOSES_DICT = HALLANDALE_DOSES_DICT
        is_extended = False
    elif pharmacy == 'Hallandale' and goals == "Escalation" and plan_duration > 1:
        DOSES_DICT = HALLANDALE_DOSES_DICT_E
        is_extended = True
    elif pharmacy == 'Hallandale' and goals == "Maintenance":
        DOSES_DICT = HALLANDALE_DOSES_DICT
        is_extended = False
    elif pharmacy == 'Hallandale':
        DOSES_DICT = HALLANDALE_DOSES_DICT
        is_extended = False
    elif pharmacy == 'Boothwyn' and source == 'System Generated - VF':
        DOSES_DICT = BOOTHWYN_DOSES_DICT_VF
        is_extended = False
    elif pharmacy == 'Boothwyn':
        DOSES_DICT = BOOTHWYN_DOSES_DICT_VF
        is_extended = False
    elif pharmacy == "AbsoluteRx":
        DOSES_DICT = ABSOLUTE_RX_DOSES_DICT
        is_extended = False
    else:
        DOSES_DICT = NO_PHARMACY
        is_extended = False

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

def prepare_manual_orders_dict(medication, initial_dose, plan_duration, goals, pharmacy, source = None) :
    orders = []
    initial_dose = float(initial_dose)

    if pharmacy == 'Hallandale' and medication == "Liraglutide":
        DOSES_DICT = HALLANDALE_DOSES_DICT
        is_extended = False
    elif pharmacy == 'Hallandale' and goals == "Escalation" and plan_duration > 1:
        DOSES_DICT = HALLANDALE_DOSES_DICT_E
        is_extended = True
    elif pharmacy == 'Hallandale' and goals == "Maintenance":
        DOSES_DICT = HALLANDALE_DOSES_DICT
        is_extended = False
    elif pharmacy == 'Hallandale':
        DOSES_DICT = HALLANDALE_DOSES_DICT
        is_extended = False
    elif pharmacy == 'Boothwyn' or pharmacy == 'Lilly Direct' or pharmacy == 'Novocare':
        DOSES_DICT = BOOTHWYN_DOSES_DICT_VF
        is_extended = False
    elif pharmacy == "AbsoluteRx":
        DOSES_DICT = ABSOLUTE_RX_DOSES_DICT
        is_extended = False
    else:
        DOSES_DICT = NO_PHARMACY
        is_extended = False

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

def generate_manual_orders(medication, initial_dose, plan_name, client_record, goals = None):
    order_date = datetime.utcnow()
    plan_duration = PLAN_MAP.get(plan_name)
    pharmacy = get_pharmacy_by_state(client_record, medication, plan_duration)
    orders, orders_type = longevity_dict(medication, client_record, initial_dose)
    if not orders:
        orders_type = False
        initial_dose = float(initial_dose)
        orders = prepare_manual_orders_dict(medication, initial_dose, plan_duration, goals, pharmacy)

    main_order = Order(
        client_record_id=client_record.id,
        order_date=order_date,
        vial_size=orders[0].get("vial_size", None),
        initial_dose=float(orders[0].get("dose")),
        tracking_number=None,
        status="Pending",
        pharmacy=pharmacy,
        shipping_carrier=None,
        medication=orders[0].get("medication", medication),
        units=orders[0].get("units"),
        order_source="System Generated - Manual",
        quantity=orders[0].get("quantity", None),
        plan_duration=plan_duration
    )
    db.session.add(main_order)
    db.session.commit()
    for item in orders[1:]:
        child_order = Order(
            client_record_id=client_record.id,
            order_date=order_date,
            vial_size=item.get("vial_size", None),
            initial_dose=float(item.get("dose")),
            tracking_number=None,
            status="Pending",
            pharmacy=pharmacy,
            shipping_carrier=None,
            medication=item.get("medication", medication),
            units=item.get("units"),
            order_source="System Generated - Manual",
            parent_order_id=main_order.id,
            quantity=item.get("quantity", None),
            plan_duration=plan_duration
        )
        db.session.add(child_order)

        if main_order.reference_order_ids is None:
            main_order.reference_order_ids = []
        main_order.reference_order_ids.append(child_order.id)
    main_order.goals = goals
    db.session.commit()
    add_order_in_pharmacy_sheet(main_order, orders, 'Manual Order')
    if pharmacy:
        add_order_notes(main_order, orders, plan_duration, None, None, orders_type)
    return main_order, orders