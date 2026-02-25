from __future__ import annotations

from enum import Enum

from pydantic import BaseModel


class WorkType(str, Enum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"


class Job(BaseModel):
    job_id: str
    title: str
    company: str
    location: str = ""
    work_type: WorkType | None = None
    description: str = ""
    salary_range: str = ""
    url: str = ""
    posted_date: str = ""
    easy_apply: bool = False
    requirements: list[str] = []
    match_score: float | None = None
    match_reasoning: str = ""


class ApplicationQuestion(BaseModel):
    question: str
    field_type: str = "text"
    options: list[str] = []
    required: bool = True
    answer: str = ""
