from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class ReviewIssue(Base):
    __tablename__ = "review_issues"

    id = Column(Integer, primary_key=True, index=True)
    review_session_id = Column(Integer, ForeignKey("review_sessions.id"), nullable=False)

    source = Column(String(50), nullable=False)  # "codebert" | "gemini" | "combined"
    category = Column(String(100), nullable=False)  # Bug|Security|Performance|Code Quality|Maintainability|Style
    severity = Column(String(50), nullable=False)  # Critical|High|Medium|Low|Info
    title = Column(String(512), nullable=False)
    file_path = Column(String(1024), nullable=True)
    line_number = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    suggestion = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    review_session = relationship("ReviewSession", back_populates="issues")
