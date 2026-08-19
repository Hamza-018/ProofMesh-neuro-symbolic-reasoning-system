"""
database/models.py — SQLAlchemy ORM models.
"""

from __future__ import annotations

import datetime
import json
from typing import Optional

from sqlalchemy import String, Text, Float, Boolean, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class ArgumentLog(Base):
    """Stores every verification request and its result."""
    __tablename__ = "argument_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    argument_text: Mapped[str] = mapped_column(Text, nullable=False)
    argument_type: Mapped[Optional[str]] = mapped_column(String(100))
    verification_status: Mapped[Optional[str]] = mapped_column(String(50))
    is_valid: Mapped[Optional[bool]] = mapped_column(Boolean)
    formalization_success: Mapped[Optional[bool]] = mapped_column(Boolean)
    parse_confidence: Mapped[Optional[float]] = mapped_column(Float)
    elapsed_ms: Mapped[Optional[float]] = mapped_column(Float)
    result_json: Mapped[Optional[str]] = mapped_column(Text)  # Full JSON result
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.utcnow
    )

    def set_result(self, result_dict: dict):
        self.result_json = json.dumps(result_dict)

    def get_result(self) -> Optional[dict]:
        return json.loads(self.result_json) if self.result_json else None


class ExperimentRunDB(Base):
    """Stores experiment run metadata."""
    __tablename__ = "experiment_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    condition: Mapped[str] = mapped_column(String(50))       # A, B, or C
    dataset_size: Mapped[int] = mapped_column(Integer)
    accuracy: Mapped[Optional[float]] = mapped_column(Float)
    precision: Mapped[Optional[float]] = mapped_column(Float)
    recall: Mapped[Optional[float]] = mapped_column(Float)
    f1: Mapped[Optional[float]] = mapped_column(Float)
    formalization_success_rate: Mapped[Optional[float]] = mapped_column(Float)
    results_json: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.utcnow
    )
