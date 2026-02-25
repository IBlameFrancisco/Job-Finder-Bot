from __future__ import annotations

import json
from pathlib import Path

from ..config import DATA_DIR
from ..models.application import Application

APPLICATIONS_FILE = DATA_DIR / "applications.json"


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_applications() -> list[Application]:
    """Load all tracked applications from disk."""
    if not APPLICATIONS_FILE.exists():
        return []
    with open(APPLICATIONS_FILE) as f:
        data = json.load(f)
    return [Application(**app) for app in data]


def save_applications(applications: list[Application]) -> None:
    """Save all tracked applications to disk."""
    _ensure_data_dir()
    with open(APPLICATIONS_FILE, "w") as f:
        json.dump([app.model_dump() for app in applications], f, indent=2, default=str)


def add_application(application: Application) -> None:
    """Add a new application to the tracker."""
    apps = load_applications()
    apps.append(application)
    save_applications(apps)


def get_application_by_job_id(job_id: str) -> Application | None:
    """Find an application by job ID."""
    apps = load_applications()
    for app in apps:
        if app.job.job_id == job_id:
            return app
    return None


def update_application(job_id: str, **updates) -> Application | None:
    """Update an existing application."""
    apps = load_applications()
    for i, app in enumerate(apps):
        if app.job.job_id == job_id:
            data = app.model_dump()
            data.update(updates)
            apps[i] = Application(**data)
            save_applications(apps)
            return apps[i]
    return None
