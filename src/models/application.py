from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from .job import ApplicationQuestion, Job


class ApplicationStatus(str, Enum):
    DRAFT = "draft"
    READY = "ready"
    SUBMITTED = "submitted"
    SKIPPED = "skipped"


class Application(BaseModel):
    job: Job
    status: ApplicationStatus = ApplicationStatus.DRAFT
    tailored_resume: str = ""
    cover_letter: str = ""
    answers: list[ApplicationQuestion] = []
    notes: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    submitted_at: str | None = None
