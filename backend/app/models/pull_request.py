from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class PullRequest(Base):
    __tablename__ = "pull_requests"

    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id"), nullable=False)

    github_pr_number = Column(Integer, nullable=False)
    title = Column(String(1024), nullable=False)
    description = Column(Text, nullable=True)
    author = Column(String(255), nullable=True)
    base_branch = Column(String(255), nullable=True)
    head_branch = Column(String(255), nullable=True)
    state = Column(String(50), default="open")

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    repository = relationship("Repository", back_populates="pull_requests")
    review_sessions = relationship("ReviewSession", back_populates="pull_request")
