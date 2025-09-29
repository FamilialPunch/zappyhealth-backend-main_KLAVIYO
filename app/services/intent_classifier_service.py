import os
from dotenv import load_dotenv
load_dotenv()

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from app.helpers.prompts import intent_template

os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
model = ChatOpenAI(model="gpt-4o-mini")
parser = StrOutputParser()

def invoke_intent_classifier(query, messages, last_intent):
	template = intent_template(query, messages, last_intent)
	chain = template | model | parser
	return chain.invoke({"input": query, "messages": messages})
	 
