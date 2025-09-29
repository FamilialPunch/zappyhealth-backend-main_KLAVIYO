import os
from langchain_openai import ChatOpenAI
from typing import Any, AsyncIterator, Dict, List, Optional, cast
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.runnables import (
    ConfigurableField,
    ConfigurableFieldSpec,
)
from langchain_core.messages import HumanMessage, AIMessage
from langchain_community.document_loaders import UnstructuredExcelLoader
from langchain_postgres.vectorstores import PGVector
from langchain_openai import OpenAIEmbeddings
from langchain_community.chat_message_histories import (
    PostgresChatMessageHistory,
)
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
load_dotenv()

embeddings = OpenAIEmbeddings()
connection = os.getenv('POSTGRES_URL_EMBEDDINDS')
DATABASE_URL = os.getenv('DATABASE_URL')
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")

def prepare_prompt_and_chain(session_id, prompt_template):
    llm = ChatOpenAI(model="gpt-4o-mini")

    with_message_history = RunnableWithMessageHistory(
        (prompt_template | llm),
        lambda session_id : PostgresChatMessageHistory(
            connection_string=DATABASE_URL,
            session_id=session_id
        ),
        input_messages_key="input",
        history_messages_key="history",
        history_factory_config=[
            ConfigurableFieldSpec(
                id="session_id",
                annotation=str,
                name="Session ID",
                description="Unique identifier for the conversation.",
                default="",
                is_shared=True,
            ),
        ],
        verbose=True,
    )
    return with_message_history

def get_context(user_query, collection_name):
    embeddings = OpenAIEmbeddings()
    store = PGVector(
        embeddings=embeddings,
        collection_name=collection_name,
        connection=connection,
        use_jsonb=True,
    )
    context = ""
    docs_with_score = store.similarity_search_with_score(user_query, k=3)
    for doc, score in docs_with_score:
        context += doc.page_content + " "
    return context

def session_messages(session_id):
    history = PostgresChatMessageHistory(
        connection_string=DATABASE_URL,
        session_id=str(session_id)
    )
    msgs = []
    for message in history.messages:
        if isinstance(message, HumanMessage):
            msgs.append({"human": message.content})
        else:
            msgs.append({"ai": message.content})
    return msgs
