from sqlalchemy import Column, String, UUID, JSON, ForeignKey, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from ..database import db
import uuid
from sqlalchemy.orm import relationship
from sqlalchemy.exc import SQLAlchemyError

class LangchainPgEmbedding(db.Model):
    id = Column(String, primary_key=True, nullable=False)
    collection_id = Column(UUID(as_uuid=True), ForeignKey('langchain_pg_collection.uuid'), nullable=False)
    # embedding = Column(LargeBinary, nullable=False)  # Adjust type as needed
    document = Column(String, nullable=True)
    cmetadata = Column(JSON, nullable=True)

    # Relationships
    collection = relationship("LangchainPgCollection", back_populates="embeddings")

    def __init__(self, id, collection_id, document=None, cmetadata=None):
        self.id = id
        self.collection_id = collection_id
        # self.embedding = embedding
        self.document = document
        self.cmetadata = cmetadata

    def to_dict(self):
        return {
            'id': self.id,
            'collection_id': self.collection_id,
            # 'embedding': self.embedding,  # Adjust as needed for binary data
            'document': self.document,
            'cmetadata': self.cmetadata
        }

    def delete(self):
        try:
            db.session.delete(self)
            db.session.commit()
            print(f"Record with ID {self.id} has been deleted.")
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error occurred: {e}")
