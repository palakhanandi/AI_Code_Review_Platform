from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class ReviewReport(Base):
    """A generated (PDF) report tied to a completed review session."""

    __tablename__ = "review_reports"

    id = Column(Integer, primary_key=True, index=True)
    review_session_id = Column(Integer, ForeignKey("review_sessions.id"), unique=True, nullable=False)

    file_path = Column(String(1024), nullable=False)
    format = Column(String(20), default="pdf")
    summary_text = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    review_session = relationship("ReviewSession", back_populates="report")
