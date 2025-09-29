from celery import shared_task

from app.services import make_embedding
from app.models import LangchainPgEmbedding

@shared_task
def create_and_update_embedding(id):
	make_embedding(id)

@shared_task
def delete_embedding_record(id):
	record = LangchainPgEmbedding.query.get(id)
	record.delete()