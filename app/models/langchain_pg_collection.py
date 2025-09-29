from sqlalchemy import Column, String, UUID, JSON, ForeignKey
from ..database import db
import uuid
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

class LangchainPgCollection(db.Model):
    uuid = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    name = Column(String, unique=True, nullable=False)
    cmetadata = Column(JSON, nullable=True)

    # Relationships
    embeddings = relationship("LangchainPgEmbedding", back_populates="collection")

    def __init__(self, name, cmetadata=None):
        self.name = name
        self.cmetadata = cmetadata

    def to_dict(self):
        return {
            'uuid': self.uuid,
            'name': self.name,
            'cmetadata': self.cmetadata
        }