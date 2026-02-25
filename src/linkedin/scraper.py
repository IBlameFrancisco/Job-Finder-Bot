from __future__ import annotations

import re
import time
from urllib.parse import quote_plus

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ..models.job import Job, WorkType
from ..models.profile import JobPreferences

JOBS_SEARCH_URL = "https://www.linkedin.com/jobs/search/"


def _build_search_url(
    keywords: str,
    location: str = "",
    remote: bool = False,
    page: int = 0,
) -> str:
    """Build a LinkedIn job search URL with filters."""
    params = [f"keywords={quote_plus(keywords)}"]
    if location:
        params.append(f"location={quote_plus(location)}")
    if remote:
        # f_WT=2 is LinkedIn's filter for remote jobs
        params.append("f_WT=2")
    # Each page shows ~25 results, start param is the offset
    if page > 0:
        params.append(f"start={page * 25}")
    # Sort by most recent
    params.append("sortBy=DD")
    return f"{JOBS_SEARCH_URL}?{'&'.join(params)}"


def _detect_work_type(text: str) -> WorkType | None:
    """Detect work type from job text."""
    text_lower = text.lower()
    if "remote" in text_lower:
        return WorkType.REMOTE
    if "hybrid" in text_lower:
        return WorkType.HYBRID
    if "on-site" in text_lower or "onsite" in text_lower:
        return WorkType.ONSITE
    return None


def _parse_job_card(card_element, driver: WebDriver) -> Job | None:
    """Parse a job card element into a Job model."""
    try:
        # Click the card to load details in the side panel
        card_element.click()
        time.sleep(1.5)

        # Extract info from the card itself
        title_el = card_element.find_element(
            By.CSS_SELECTOR, ".job-card-list__title, .job-card-container__link"
        )
        title = title_el.text.strip()
        url = title_el.get_attribute("href") or ""

        company_el = card_element.find_element(
            By.CSS_SELECTOR,
            ".job-card-container__primary-description, .artdeco-entity-lockup__subtitle",
        )
        company = company_el.text.strip()

        location = ""
        try:
            loc_el = card_element.find_element(
                By.CSS_SELECTOR,
                ".job-card-container__metadata-item, .artdeco-entity-lockup__caption",
            )
            location = loc_el.text.strip()
        except Exception:
            pass

        # Check for Easy Apply badge
        easy_apply = False
        try:
            card_element.find_element(
                By.CSS_SELECTOR, ".job-card-container__apply-method"
            )
            easy_apply = True
        except Exception:
            pass

        # Extract job ID from URL
        job_id = ""
        if url:
            match = re.search(r"/view/(\d+)", url)
            if match:
                job_id = match.group(1)

        # Try to get the full description from the side panel
        description = ""
        requirements: list[str] = []
        try:
            wait = WebDriverWait(driver, 5)
            desc_el = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, ".jobs-description__content, .jobs-box__html-content")
                )
            )
            description = desc_el.text.strip()

            # Try to extract requirements/qualifications
            soup = BeautifulSoup(desc_el.get_attribute("innerHTML") or "", "html.parser")
            for li in soup.find_all("li"):
                text = li.get_text(strip=True)
                if text:
                    requirements.append(text)
        except Exception:
            pass

        # Detect salary if mentioned
        salary_range = ""
        try:
            salary_el = driver.find_element(
                By.CSS_SELECTOR,
                ".jobs-unified-top-card__job-insight--highlight, .salary-main-rail__data-body",
            )
            salary_range = salary_el.text.strip()
        except Exception:
            pass

        return Job(
            job_id=job_id or url,
            title=title,
            company=company,
            location=location,
            work_type=_detect_work_type(f"{location} {description}"),
            description=description,
            salary_range=salary_range,
            url=url.split("?")[0] if url else "",
            easy_apply=easy_apply,
            requirements=requirements[:20],  # Cap at 20
        )
    except Exception:
        return None


def search_jobs(
    driver: WebDriver,
    preferences: JobPreferences,
    max_results: int = 25,
) -> list[Job]:
    """Search LinkedIn for jobs matching the user's preferences."""
    keywords = " ".join(preferences.titles[:2] + preferences.keywords[:3])
    location = preferences.locations[0] if preferences.locations else ""
    remote = preferences.remote

    url = _build_search_url(keywords, location, remote)
    driver.get(url)

    wait = WebDriverWait(driver, 15)
    try:
        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".jobs-search-results-list, .jobs-search__results-list")
            )
        )
    except Exception:
        return []

    # Scroll to load more results
    time.sleep(2)
    results_container = driver.find_element(
        By.CSS_SELECTOR, ".jobs-search-results-list, .jobs-search__results-list"
    )
    driver.execute_script(
        "arguments[0].scrollTop = arguments[0].scrollHeight", results_container
    )
    time.sleep(2)

    # Find all job cards
    cards = driver.find_elements(
        By.CSS_SELECTOR,
        ".job-card-container, .jobs-search-results__list-item",
    )

    jobs: list[Job] = []
    for card in cards[:max_results]:
        job = _parse_job_card(card, driver)
        if job:
            # Filter out excluded keywords
            full_text = f"{job.title} {job.description}".lower()
            if any(kw.lower() in full_text for kw in preferences.exclude_keywords):
                continue
            jobs.append(job)

    return jobs
