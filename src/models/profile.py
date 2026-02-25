from __future__ import annotations

from pydantic import BaseModel


class Education(BaseModel):
    institution: str
    degree: str
    field: str
    graduation_year: int
    gpa: str | None = None
    highlights: list[str] = []


class Experience(BaseModel):
    company: str
    title: str
    start_date: str
    end_date: str = "Present"
    location: str = ""
    description: str = ""
    highlights: list[str] = []


class Project(BaseModel):
    name: str
    description: str
    technologies: list[str] = []
    url: str = ""


class JobPreferences(BaseModel):
    titles: list[str] = []
    locations: list[str] = []
    remote: bool = True
    hybrid: bool = True
    onsite: bool = False
    min_salary: int | None = None
    max_salary: int | None = None
    industries: list[str] = []
    company_sizes: list[str] = []
    keywords: list[str] = []
    exclude_keywords: list[str] = []


class PersonalInfo(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: str = ""
    location: str = ""
    linkedin_url: str = ""
    github_url: str = ""
    website: str = ""
    summary: str = ""


class Profile(BaseModel):
    personal: PersonalInfo
    education: list[Education] = []
    experience: list[Experience] = []
    projects: list[Project] = []
    skills: list[str] = []
    certifications: list[str] = []
    languages: list[str] = []
    preferences: JobPreferences = JobPreferences()
    custom_answers: dict[str, str] = {}
    personality_notes: str = ""
