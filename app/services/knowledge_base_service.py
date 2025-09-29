from app.models import Category
from app.database import db
from app.services import knowledge_base_spreadsheet
from app.models import find_or_create_category, KnowledgeBase

# categories = [ "Order Related", "Account Related", "Running Program", "Pricing", "General" ]

# def seed_categories():
#     for category_name in categories:
#         find_or_create_category(category_name)

def import_data_from_knowledge_base_sheet():
    spreadsheet = knowledge_base_spreadsheet()
    sheets = spreadsheet.worksheets()
    for sheet in sheets:
        title = sheet.title.strip()
        print(f"-------------------------- Importing sheet --> {title} --------------------------")
        category = find_or_create_category(title)
        if category:
            print("=============================== Category Found =================================")
            print("=============================== Category Found =================================")
            print("=============================== Category Found =================================")
            print("=============================== Category Found =================================")
            print("=============================== Category Found =================================")
            print("=============================== Category Found =================================")
            print("=============================== Category Found =================================")
            print("=============================== Category Found =================================")
        questions = sheet.get_all_records()
        for question in questions:
            print(question)
            if question['Question']:
                base = KnowledgeBase(
                    question = question.get('Question', '').strip(),
                    answer = question.get('Answer', '').strip(),
                    category_id = str(category.id),
                    sub_category = question.get('Sub Category', '').strip()
                )
                db.session.add(base)

        print(f"-------------------------- Done Importing sheet --> {title} --------------------------")
        db.session.commit()
