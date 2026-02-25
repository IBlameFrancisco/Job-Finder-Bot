from __future__ import annotations

from ..models.job import Job
from ..models.profile import Profile
from .claude_client import ask_claude


def tailor_resume(profile: Profile, job: Job) -> str:
    """Use Claude to tailor the user's resume for a specific job."""
    prompt = f"""I need you to create a tailored resume for the following job posting.
Rewrite my resume content to highlight the most relevant experience, skills,
and achievements for this specific role. Keep it honest — don't fabricate
anything — but emphasize what matters most.

## Job Details
- Title: {job.title}
- Company: {job.company}
- Location: {job.location}
- Description:
{job.description}

## Requirements
{chr(10).join(f'- {r}' for r in job.requirements) if job.requirements else 'Not specified'}

## Instructions
- Output a clean, ATS-friendly resume in Markdown format.
- Lead with a tailored summary (2-3 sentences) specific to this role.
- Prioritize experience and skills that match the job requirements.
- Use strong action verbs and quantified achievements where possible.
- Keep it to 1 page worth of content.
- Do NOT include a header like "Resume" — start with my name and contact info.
"""
    return ask_claude(profile, prompt, max_tokens=3000)


def generate_cover_letter(profile: Profile, job: Job) -> str:
    """Use Claude to generate a cover letter for a specific job."""
    prompt = f"""Write a concise, compelling cover letter for the following job.
It should sound like me — authentic, specific, and not generic.
Reference specific things about the company and role that genuinely
interest me based on my background and preferences.

## Job Details
- Title: {job.title}
- Company: {job.company}
- Location: {job.location}
- Description:
{job.description}

## Instructions
- Keep it under 300 words.
- Open with something specific about why this role/company appeals to me.
- Connect my experience directly to their needs.
- Close with enthusiasm and a call to action.
- No "Dear Hiring Manager" — use a modern, direct opening.
- Output plain text, not Markdown.
"""
    return ask_claude(profile, prompt, max_tokens=1500)
