from sqlalchemy import Column, Integer, Text, JSON
from ..database import db

class MessageStore(db.Model):
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Text, nullable=False)
    message = Column(JSON, nullable=False)
