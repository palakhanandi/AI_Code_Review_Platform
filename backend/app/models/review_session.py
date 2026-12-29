from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class ReviewSession(Base):
    """Represents a single 'run' of the hybrid review pipeline against a PR."""

    __tablename__ = "review_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    pull_request_id = Column(Integer, ForeignKey("pull_requests.id"), nullable=False)

    status = Column(String(50), default="pending")  # pending|running|completed|failed
    error_message = Column(String(2048), nullable=True)

    # CodeBERT results (aggregate across analyzed files; per-file detail is
    # kept in the JSON blob for transparency).
    codebert_vulnerable_probability = Column(Float, nullable=True)
    codebert_predicted_label = Column(String(50), nullable=True)  # vulnerable|non_vulnerable
    codebert_model_source = Column(String(50), nullable=True)  # trained | huggingface_space | demo_fallback | unavailable | not_applicable
    codebert_per_file = Column(JSON, nullable=True)

    # Gemini results
    gemini_summary = Column(String(4096), nullable=True)
    gemini_overall_score = Column(Integer, nullable=True)
    gemini_raw_response = Column(JSON, nullable=True)

    files_analyzed = Column(Integer, default=0)
    lines_changed = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="review_sessions")
    pull_request = relationship("PullRequest", back_populates="review_sessions")
    issues = relationship("ReviewIssue", back_populates="review_session", cascade="all, delete-orphan")
    report = relationship("ReviewReport", back_populates="review_session", uselist=False)
