from langchain_core.documents import Document
import time
from app.helpers.embeddings_helper import create_embedding, similarity_search
from app.models import Category, KnowledgeBase, LangchainPgEmbedding, LangchainPgCollection

def make_embedding(knowledge_base_id):
    time.sleep(5)
    knowledge_base = KnowledgeBase.query.get(knowledge_base_id)
    category_name = knowledge_base.category.name
    # embedding = LangchainPgEmbedding.query.get(knowledge_base_id)
    # collection_name = embedding.collection.name
    document = Document(
        page_content=f"\nQuestion: {knowledge_base.question}\n\nAnswer: {knowledge_base.answer}",
        metadata={
            "id": str(knowledge_base.id),
            "category": category_name,
            "Question": knowledge_base.question,
            "Answer": knowledge_base.answer
        }
    )
    create_embedding([document], category_name)

def make_embeddings():
    categories = Category.query.all()
    for category in categories:
        name = category.name
        print(name)
        questions = category.knowledge_bases
        if questions:
            documents = []
            for question in questions:
                document = Document(
                    page_content=f"\nQuestion: {question.question}\n\nAnswer: {question.answer}\n\nSub Category: {question.sub_category}",
                    metadata={
                        "id": str(question.id),
                        "category": name,
                        "Question": question.question,
                        "Answer": question.answer,
                        "Sub Category": question.sub_category
                    }
                )
                documents.append(document)
            create_embedding(documents, name)