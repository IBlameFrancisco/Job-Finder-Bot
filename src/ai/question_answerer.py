from __future__ import annotations

from ..models.job import ApplicationQuestion, Job
from ..models.profile import Profile
from .claude_client import ask_claude

# Common question patterns mapped to custom_answers keys
QUESTION_PATTERNS: dict[str, list[str]] = {
    "work_authorization": [
        "authorized to work",
        "legally authorized",
        "work authorization",
        "right to work",
        "eligibility to work",
    ],
    "sponsorship_needed": [
        "sponsorship",
        "visa sponsorship",
        "require sponsorship",
        "immigration sponsorship",
    ],
    "years_of_experience": [
        "years of experience",
        "how many years",
        "total experience",
    ],
    "willing_to_relocate": [
        "relocate",
        "relocation",
        "willing to move",
    ],
    "earliest_start_date": [
        "start date",
        "earliest start",
        "when can you start",
        "available to start",
        "notice period",
    ],
}


def _match_custom_answer(question: str, profile: Profile) -> str | None:
    """Try to match a question to a pre-filled custom answer."""
    question_lower = question.lower()
    for answer_key, patterns in QUESTION_PATTERNS.items():
        if any(pattern in question_lower for pattern in patterns):
            return profile.custom_answers.get(answer_key)
    return None


def answer_question(
    profile: Profile,
    question: ApplicationQuestion,
    job: Job,
) -> str:
    """Answer an application question using pre-filled answers or Claude."""
    # First, try to match against known question patterns
    custom = _match_custom_answer(question.question, profile)
    if custom:
        return custom

    # For select/radio fields with options, pick the best one
    if question.options:
        return _answer_choice_question(profile, question, job)

    # For free-text questions, use Claude
    return _answer_freetext_question(profile, question, job)


def _answer_choice_question(
    profile: Profile,
    question: ApplicationQuestion,
    job: Job,
) -> str:
    """Use Claude to pick the best option for a multiple-choice question."""
    options_str = "\n".join(f"- {opt}" for opt in question.options)
    prompt = f"""I'm applying to {job.title} at {job.company}.
The application asks:

"{question.question}"

The available options are:
{options_str}

Based on my profile, which option should I select?
Reply with ONLY the exact text of the best option, nothing else."""

    answer = ask_claude(profile, prompt, max_tokens=100).strip()

    # Verify the answer matches an option (fuzzy)
    answer_lower = answer.lower().strip('"\'')
    for opt in question.options:
        if opt.lower() == answer_lower or answer_lower in opt.lower():
            return opt

    # Fallback to the raw answer
    return answer


def _answer_freetext_question(
    profile: Profile,
    question: ApplicationQuestion,
    job: Job,
) -> str:
    """Use Claude to write a free-text answer to an application question."""
    prompt = f"""I'm applying to {job.title} at {job.company}.
The application asks:

"{question.question}"

Write a concise, authentic answer as if you were me.
- Draw from my actual experience and background.
- Be specific, not generic.
- Keep it brief unless the question asks for a detailed response.
- If it's a simple factual question (like a number or yes/no), just give the direct answer.
- Do not include any preamble like "Here's my answer:" — just write the answer itself.
"""
    return ask_claude(profile, prompt, max_tokens=500).strip()


def answer_all_questions(
    profile: Profile,
    questions: list[ApplicationQuestion],
    job: Job,
) -> list[ApplicationQuestion]:
    """Answer a batch of application questions."""
    answered = []
    for q in questions:
        q.answer = answer_question(profile, q, job)
        answered.append(q)
    return answered
