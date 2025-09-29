from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from app.models import Intent, Category, KnowledgeBase, AiPrompt
from app.helpers.embeddings_helper import similarity_search, retrieve_intents
from celery.contrib import rdb

def intent_classification_prompt(intents, searched_intents, messages, last_intent):
    prompt = AiPrompt.query.filter_by(name="Intent Classifier Prompt").first().prompt
    filled_prompt = prompt.format(
        intents=intents,
        searched_intents=searched_intents,
        messages=messages,
        last_intent=last_intent
    )
    return filled_prompt

def make_prompt(name):
    return AiPrompt.query.filter_by(name=name).first().prompt

def intent_template(query, messages, last_intent):
    categories = Category.query.all()
    category_names = [category.name for category in categories]
    intents = ", ".join(category_names)
    searched_intents = retrieve_intents(query)
    print(searched_intents)
    template = intent_classification_prompt(intents, searched_intents, messages, last_intent)
    print(template)
    return ChatPromptTemplate.from_messages([
        ('system', template),
        ('user', '{input}')
    ])

def order_related_template():
    return ChatPromptTemplate.from_messages([
        ("system", make_prompt("Order Prompt")),
        MessagesPlaceholder(variable_name="history"),
        ("user", "{input}")
    ])

def general_template():
    return ChatPromptTemplate.from_messages([
        ("system", make_prompt("General Prompt")),
        MessagesPlaceholder(variable_name="history"),
        ("user", "{input}")
    ])