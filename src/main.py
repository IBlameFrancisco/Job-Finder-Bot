"""Job Finder Bot - CLI entry point.

Find LinkedIn jobs, tailor resumes, and auto-fill applications using Claude AI.
"""

from __future__ import annotations

import sys
from datetime import datetime

import click
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from .ai.job_matcher import rank_jobs
from .ai.question_answerer import answer_all_questions
from .ai.resume_tailor import generate_cover_letter, tailor_resume
from .config import load_profile
from .linkedin.applicant import fill_and_review_application, get_application_questions
from .linkedin.auth import create_driver, login
from .linkedin.scraper import search_jobs
from .models.application import Application, ApplicationStatus
from .storage.tracker import add_application, load_applications, save_applications

console = Console()


@click.group()
def cli():
    """Job Finder Bot - AI-powered job search and application assistant."""
    pass


@cli.command()
def profile():
    """Show your loaded profile summary."""
    try:
        p = load_profile()
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        return

    console.print(Panel(f"[bold]{p.personal.first_name} {p.personal.last_name}[/bold]\n"
                        f"{p.personal.email} | {p.personal.phone}\n"
                        f"{p.personal.location}\n\n"
                        f"[dim]{p.personal.summary}[/dim]",
                        title="Your Profile"))

    console.print(f"\n[bold]Skills:[/bold] {', '.join(p.skills)}")
    console.print(f"[bold]Target roles:[/bold] {', '.join(p.preferences.titles)}")
    console.print(f"[bold]Preferred locations:[/bold] {', '.join(p.preferences.locations)}")
    console.print(f"[bold]Experience entries:[/bold] {len(p.experience)}")
    console.print(f"[bold]Education entries:[/bold] {len(p.education)}")


@cli.command()
@click.option("--max-results", "-n", default=25, help="Maximum number of jobs to fetch.")
@click.option("--headless/--no-headless", default=False, help="Run browser in headless mode.")
@click.option("--score/--no-score", default=True, help="Score jobs with AI matching.")
def search(max_results: int, headless: bool, score: bool):
    """Search LinkedIn for matching jobs and rank them."""
    try:
        profile = load_profile()
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        return

    console.print("[bold]Starting job search...[/bold]\n")
    console.print(f"  Keywords: {', '.join(profile.preferences.titles + profile.preferences.keywords)}")
    console.print(f"  Location: {', '.join(profile.preferences.locations)}")
    console.print(f"  Remote: {profile.preferences.remote}\n")

    with console.status("Launching browser and logging in to LinkedIn..."):
        driver = create_driver(headless=headless)
        try:
            login(driver)
        except Exception as e:
            console.print(f"[red]Login failed: {e}[/red]")
            console.print("[yellow]Tip: Check your LINKEDIN_EMAIL and LINKEDIN_PASSWORD in .env[/yellow]")
            driver.quit()
            return

    with console.status("Searching for jobs..."):
        jobs = search_jobs(driver, profile.preferences, max_results=max_results)

    driver.quit()

    if not jobs:
        console.print("[yellow]No jobs found matching your criteria.[/yellow]")
        return

    console.print(f"\n[green]Found {len(jobs)} jobs![/green]\n")

    if score:
        with console.status("Scoring jobs with AI..."):
            jobs = rank_jobs(profile, jobs)

    # Display results in a table
    table = Table(title="Job Search Results")
    table.add_column("#", style="dim", width=4)
    table.add_column("Score", width=6)
    table.add_column("Title", style="bold")
    table.add_column("Company")
    table.add_column("Location")
    table.add_column("Easy Apply", width=10)

    for i, job in enumerate(jobs, 1):
        score_str = f"{job.match_score:.0f}" if job.match_score is not None else "—"
        score_color = "green" if (job.match_score or 0) >= 70 else "yellow" if (job.match_score or 0) >= 50 else "red"
        table.add_row(
            str(i),
            f"[{score_color}]{score_str}[/{score_color}]",
            job.title,
            job.company,
            job.location,
            "[green]Yes[/green]" if job.easy_apply else "No",
        )

    console.print(table)

    # Save as draft applications
    for job in jobs:
        app = Application(job=job, status=ApplicationStatus.DRAFT)
        add_application(app)

    console.print(f"\n[dim]Saved {len(jobs)} jobs to your applications tracker.[/dim]")
    console.print("[dim]Run [bold]jobbot apply[/bold] to start applying.[/dim]")


@cli.command()
@click.option("--headless/--no-headless", default=False, help="Run browser in headless mode.")
def apply(headless: bool):
    """Review and apply to saved jobs (semi-automatic)."""
    try:
        profile = load_profile()
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        return

    applications = load_applications()
    drafts = [a for a in applications if a.status == ApplicationStatus.DRAFT]

    if not drafts:
        console.print("[yellow]No draft applications found. Run 'jobbot search' first.[/yellow]")
        return

    console.print(f"\n[bold]You have {len(drafts)} draft applications.[/bold]\n")

    driver = None

    for i, app in enumerate(drafts, 1):
        job = app.job
        console.print(Panel(
            f"[bold]{job.title}[/bold] at {job.company}\n"
            f"Location: {job.location}\n"
            f"Score: {job.match_score or '—'}/100\n"
            f"{job.match_reasoning}\n\n"
            f"[dim]{job.description[:500]}{'...' if len(job.description) > 500 else ''}[/dim]",
            title=f"Job {i}/{len(drafts)}",
        ))

        action = Prompt.ask(
            "What would you like to do?",
            choices=["apply", "resume", "cover", "skip", "quit"],
            default="apply",
        )

        if action == "quit":
            break
        elif action == "skip":
            app.status = ApplicationStatus.SKIPPED
            continue
        elif action == "resume":
            # Generate tailored resume
            with console.status("Tailoring your resume with AI..."):
                resume = tailor_resume(profile, job)
            console.print(Panel(resume, title="Tailored Resume"))
            app.tailored_resume = resume
            if not Confirm.ask("Continue to apply?"):
                continue
        elif action == "cover":
            # Generate cover letter
            with console.status("Writing cover letter with AI..."):
                letter = generate_cover_letter(profile, job)
            console.print(Panel(letter, title="Cover Letter"))
            app.cover_letter = letter
            if not Confirm.ask("Continue to apply?"):
                continue

        if not job.easy_apply:
            console.print("[yellow]This job doesn't support Easy Apply. Opening in browser...[/yellow]")
            if driver is None:
                driver = create_driver(headless=headless)
                login(driver)
            if job.url:
                driver.get(job.url)
            console.print("[dim]Apply manually in the browser, then press Enter to continue.[/dim]")
            input()
            app.status = ApplicationStatus.SUBMITTED
            app.submitted_at = datetime.now().isoformat()
            continue

        # Easy Apply flow
        if driver is None:
            with console.status("Launching browser..."):
                driver = create_driver(headless=headless)
                login(driver)

        with console.status("Extracting application questions..."):
            questions = get_application_questions(driver, job)

        if questions:
            with console.status("Answering application questions with AI..."):
                answered = answer_all_questions(profile, questions, job)

            console.print(f"\n[bold]Application Questions ({len(answered)}):[/bold]")
            for q in answered:
                console.print(f"  [cyan]Q:[/cyan] {q.question}")
                console.print(f"  [green]A:[/green] {q.answer}\n")

            if not Confirm.ask("Fill in these answers and proceed to review?"):
                app.status = ApplicationStatus.SKIPPED
                continue

            app.answers = answered

        with console.status("Filling in application..."):
            fill_and_review_application(driver, job, app.answers)

        console.print("\n[bold yellow]Application is filled in and ready for your review.[/bold yellow]")
        console.print("[bold yellow]Review the application in the browser and submit manually.[/bold yellow]")
        submitted = Confirm.ask("Did you submit the application?")

        if submitted:
            app.status = ApplicationStatus.SUBMITTED
            app.submitted_at = datetime.now().isoformat()
            console.print("[green]Marked as submitted![/green]")
        else:
            app.status = ApplicationStatus.READY
            console.print("[dim]Saved as ready for later.[/dim]")

    # Save all updates
    save_applications(applications)

    if driver:
        driver.quit()

    console.print("\n[bold]Session complete![/bold]")
    submitted_count = sum(1 for a in applications if a.status == ApplicationStatus.SUBMITTED)
    console.print(f"Total submitted: {submitted_count}")


@cli.command()
@click.argument("job_index", type=int, default=1)
def resume(job_index: int):
    """Generate a tailored resume for a saved job (by index, 1-based)."""
    try:
        profile = load_profile()
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        return

    applications = load_applications()
    if not applications:
        console.print("[yellow]No saved jobs. Run 'jobbot search' first.[/yellow]")
        return

    if job_index < 1 or job_index > len(applications):
        console.print(f"[red]Invalid index. Choose 1-{len(applications)}.[/red]")
        return

    app = applications[job_index - 1]
    console.print(f"\nTailoring resume for: [bold]{app.job.title}[/bold] at {app.job.company}\n")

    with console.status("Generating tailored resume..."):
        tailored = tailor_resume(profile, app.job)

    console.print(Panel(tailored, title="Tailored Resume"))

    app.tailored_resume = tailored
    save_applications(applications)
    console.print("[dim]Resume saved to your application tracker.[/dim]")


@cli.command()
@click.argument("job_index", type=int, default=1)
def cover(job_index: int):
    """Generate a cover letter for a saved job (by index, 1-based)."""
    try:
        profile = load_profile()
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        return

    applications = load_applications()
    if not applications:
        console.print("[yellow]No saved jobs. Run 'jobbot search' first.[/yellow]")
        return

    if job_index < 1 or job_index > len(applications):
        console.print(f"[red]Invalid index. Choose 1-{len(applications)}.[/red]")
        return

    app = applications[job_index - 1]
    console.print(f"\nWriting cover letter for: [bold]{app.job.title}[/bold] at {app.job.company}\n")

    with console.status("Generating cover letter..."):
        letter = generate_cover_letter(profile, app.job)

    console.print(Panel(letter, title="Cover Letter"))

    app.cover_letter = letter
    save_applications(applications)
    console.print("[dim]Cover letter saved to your application tracker.[/dim]")


@cli.command()
def status():
    """Show application tracking summary."""
    applications = load_applications()
    if not applications:
        console.print("[yellow]No applications tracked yet. Run 'jobbot search' first.[/yellow]")
        return

    table = Table(title="Application Tracker")
    table.add_column("#", style="dim", width=4)
    table.add_column("Status", width=12)
    table.add_column("Title", style="bold")
    table.add_column("Company")
    table.add_column("Score", width=6)
    table.add_column("Date")

    status_colors = {
        "draft": "dim",
        "ready": "yellow",
        "submitted": "green",
        "skipped": "red",
    }

    for i, app in enumerate(applications, 1):
        color = status_colors.get(app.status.value, "white")
        score = f"{app.job.match_score:.0f}" if app.job.match_score else "—"
        table.add_row(
            str(i),
            f"[{color}]{app.status.value}[/{color}]",
            app.job.title,
            app.job.company,
            score,
            app.created_at[:10] if app.created_at else "",
        )

    console.print(table)

    # Summary stats
    total = len(applications)
    submitted = sum(1 for a in applications if a.status == ApplicationStatus.SUBMITTED)
    drafts = sum(1 for a in applications if a.status == ApplicationStatus.DRAFT)
    console.print(f"\n[bold]Total:[/bold] {total} | "
                  f"[green]Submitted:[/green] {submitted} | "
                  f"[dim]Drafts:[/dim] {drafts}")


def main():
    cli()


if __name__ == "__main__":
    main()
