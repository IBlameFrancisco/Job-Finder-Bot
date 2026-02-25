from __future__ import annotations

import anthropic

from ..config import get_anthropic_api_key
from ..models.profile import Profile

_client: anthropic.Anthropic | None = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=get_anthropic_api_key())
    return _client


def build_system_prompt(profile: Profile) -> str:
    """Build a system prompt that gives Claude full context about the user."""
    return f"""You are an AI assistant helping {profile.personal.first_name} {profile.personal.last_name} with job applications.

Here is everything you know about them:

## Personal Info
- Name: {profile.personal.first_name} {profile.personal.last_name}
- Email: {profile.personal.email}
- Phone: {profile.personal.phone}
- Location: {profile.personal.location}
- LinkedIn: {profile.personal.linkedin_url}
- GitHub: {profile.personal.github_url}
- Website: {profile.personal.website}

## Summary
{profile.personal.summary}

## Education
{_format_education(profile)}

## Work Experience
{_format_experience(profile)}

## Projects
{_format_projects(profile)}

## Skills
{', '.join(profile.skills)}

## Certifications
{', '.join(profile.certifications) if profile.certifications else 'None listed'}

## Languages
{', '.join(profile.languages) if profile.languages else 'English'}

## Pre-filled Answers
{_format_custom_answers(profile)}

## Personality & Working Style
{profile.personality_notes}

## Job Preferences
- Target roles: {', '.join(profile.preferences.titles)}
- Preferred locations: {', '.join(profile.preferences.locations)}
- Remote: {profile.preferences.remote} | Hybrid: {profile.preferences.hybrid} | Onsite: {profile.preferences.onsite}
- Min salary: {profile.preferences.min_salary or 'Not specified'}
- Industries: {', '.join(profile.preferences.industries)}
- Key skills/keywords: {', '.join(profile.preferences.keywords)}

When writing responses, match {profile.personal.first_name}'s voice and personality.
Be authentic and specific — avoid generic filler. Use concrete examples from their experience."""


def _format_education(profile: Profile) -> str:
    lines = []
    for edu in profile.education:
        lines.append(f"- {edu.degree} in {edu.field} from {edu.institution} ({edu.graduation_year})")
        if edu.gpa:
            lines.append(f"  GPA: {edu.gpa}")
        for h in edu.highlights:
            lines.append(f"  - {h}")
    return '\n'.join(lines) if lines else 'None listed'


def _format_experience(profile: Profile) -> str:
    lines = []
    for exp in profile.experience:
        lines.append(f"- {exp.title} at {exp.company} ({exp.start_date} — {exp.end_date})")
        if exp.location:
            lines.append(f"  Location: {exp.location}")
        if exp.description:
            lines.append(f"  {exp.description}")
        for h in exp.highlights:
            lines.append(f"  - {h}")
    return '\n'.join(lines) if lines else 'None listed'


def _format_projects(profile: Profile) -> str:
    lines = []
    for proj in profile.projects:
        lines.append(f"- {proj.name}: {proj.description}")
        if proj.technologies:
            lines.append(f"  Tech: {', '.join(proj.technologies)}")
        if proj.url:
            lines.append(f"  URL: {proj.url}")
    return '\n'.join(lines) if lines else 'None listed'


def _format_custom_answers(profile: Profile) -> str:
    lines = []
    for key, val in profile.custom_answers.items():
        lines.append(f"- {key}: {val}")
    return '\n'.join(lines) if lines else 'None'


def ask_claude(profile: Profile, prompt: str, max_tokens: int = 2048) -> str:
    """Send a prompt to Claude with full profile context."""
    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=max_tokens,
        system=build_system_prompt(profile),
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text
