import os
from sqlalchemy import text
from langchain_core.documents import Document
from langchain_postgres import PGVector
from langchain_postgres.vectorstores import PGVector
from langchain_openai import OpenAIEmbeddings

from ..database import db

embeddings = OpenAIEmbeddings()
connection = os.environ.get('POSTGRES_URL_EMBEDDINDS')



#  Operator          Description

#     +           element-wise addition
#     -           element-wise subtraction
#     *           element-wise multiplication
#     ||          concatenate
#     <->         Euclidean distance
#     <#>         negative inner product
#     <=>         cosine distance
#     <+>         taxicab distance

def retrieve_intents(query):
    query_embedding = embeddings.embed_query(query)
    sql = text(f"SELECT cmetadata FROM langchain_pg_embedding ORDER BY embedding <=> '{query_embedding}' LIMIT 6;")
    result = db.session.execute(sql)
    rows = result.fetchall()
    documents = [dict(zip(result.keys(), row)) for row in rows]
    searched_documents = []
    for document in documents:
        metadata = document.get('cmetadata', {})
        question = metadata.get('Question', '')
        answer = metadata.get('Answer', '')
        intent = metadata.get('category', '')
        searched_documents.append(f"Intent --> {intent}, Q/A --> {question} / {answer}\n")
    return "".join(searched_documents)

def vector_store(collection_name):
    return PGVector(
        embeddings=embeddings,
        collection_name=collection_name,
        connection=connection,
        use_jsonb=True,
    )

def create_embedding(documents, collection_name):
    print(documents)
    vectorstore = vector_store(collection_name)
    vectorstore.add_documents(documents, ids=[doc.metadata["id"] for doc in documents])
    
def similarity_search(query, collection_name):
    output = []
    vectorstore = vector_store(collection_name)
    knowledge_bases = vectorstore.similarity_search(
        query,
        k=6
    )
    for knowledge_base in knowledge_bases:
        output.append(f"{knowledge_base.metadata.get('Question')}\n")
        output.append(f"System Response: {knowledge_base.metadata.get('Answer')}\n\n")
    data = "".join(output)
    print("===================================================================================================")
    print("===================================================================================================")
    print("===================================== Knowledge Base Supplied =====================================\n")
    print(data)
    print("\n===================================== Knowledge Base Supplied =====================================")
    print("===================================================================================================")
    print("===================================================================================================")
    return  data

