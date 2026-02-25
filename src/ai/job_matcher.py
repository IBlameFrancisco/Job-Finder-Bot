from __future__ import annotations

import json

from ..models.job import Job
from ..models.profile import Profile
from .claude_client import ask_claude


def score_job(profile: Profile, job: Job) -> Job:
    """Use Claude to score how well a job matches the user's profile."""
    prompt = f"""Rate how well this job matches my profile on a scale of 0-100.
Consider: skill overlap, experience level match, location/remote preferences,
industry interest, and career trajectory.

## Job
- Title: {job.title}
- Company: {job.company}
- Location: {job.location}
- Work type: {job.work_type.value if job.work_type else 'Unknown'}
- Description:
{job.description[:2000]}

Respond in this exact JSON format:
{{"score": <number 0-100>, "reasoning": "<1-2 sentence explanation>"}}
"""
    response = ask_claude(profile, prompt, max_tokens=200)

    try:
        # Parse the JSON from the response
        # Handle cases where Claude wraps it in markdown code blocks
        text = response.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        data = json.loads(text)
        job.match_score = float(data["score"])
        job.match_reasoning = data.get("reasoning", "")
    except (json.JSONDecodeError, KeyError, ValueError):
        job.match_score = 50.0
        job.match_reasoning = "Could not parse match score"

    return job


def rank_jobs(profile: Profile, jobs: list[Job]) -> list[Job]:
    """Score and rank a list of jobs by match quality."""
    scored = [score_job(profile, job) for job in jobs]
    scored.sort(key=lambda j: j.match_score or 0, reverse=True)
    return scored
