from sqlalchemy import Column, String, Integer, DateTime
from sqlalchemy.sql import func
from app.core.database import Base
import uuid

def generate_uuid():
    return f"doc-{uuid.uuid4().hex[:12]}"

class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    content_type = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    storage_path = Column(String, nullable=False)
    status = Column(String, default="uploaded")
    page_count = Column(Integer, nullable=True)
    chunk_count = Column(Integer, nullable=True)
    processing_error = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())
    
    # Ownership
    user_id = Column(String, nullable=True, default="usr-admin-001")
    uploaded_by = Column(String, nullable=True, default="admin@superdocs.app")
