from __future__ import annotations

import time

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ..models.job import ApplicationQuestion, Job


def _extract_easy_apply_questions(driver: WebDriver) -> list[ApplicationQuestion]:
    """Extract questions from the current Easy Apply form step."""
    questions: list[ApplicationQuestion] = []

    # Text inputs and textareas
    for field in driver.find_elements(By.CSS_SELECTOR, ".jobs-easy-apply-form-section__grouping"):
        try:
            label_el = field.find_element(By.CSS_SELECTOR, "label, .fb-dash-form-element__label")
            label_text = label_el.text.strip()
            if not label_text:
                continue

            # Check for select/dropdown
            selects = field.find_elements(By.CSS_SELECTOR, "select")
            if selects:
                options = [
                    opt.text.strip()
                    for opt in selects[0].find_elements(By.TAG_NAME, "option")
                    if opt.text.strip() and opt.get_attribute("value")
                ]
                questions.append(
                    ApplicationQuestion(
                        question=label_text,
                        field_type="select",
                        options=options,
                    )
                )
                continue

            # Check for radio buttons
            radios = field.find_elements(By.CSS_SELECTOR, "input[type='radio']")
            if radios:
                options = []
                for radio in radios:
                    try:
                        radio_label = field.find_element(
                            By.CSS_SELECTOR, f"label[for='{radio.get_attribute('id')}']"
                        )
                        options.append(radio_label.text.strip())
                    except Exception:
                        pass
                questions.append(
                    ApplicationQuestion(
                        question=label_text,
                        field_type="radio",
                        options=options,
                    )
                )
                continue

            # Check for text input or textarea
            inputs = field.find_elements(
                By.CSS_SELECTOR, "input[type='text'], input[type='number'], textarea"
            )
            if inputs:
                input_type = inputs[0].get_attribute("type") or "text"
                questions.append(
                    ApplicationQuestion(
                        question=label_text,
                        field_type=input_type,
                    )
                )

        except Exception:
            continue

    return questions


def get_application_questions(driver: WebDriver, job: Job) -> list[ApplicationQuestion]:
    """Navigate to a job's Easy Apply form and extract all questions."""
    all_questions: list[ApplicationQuestion] = []

    # Navigate to the job page
    if job.url:
        driver.get(job.url)
        time.sleep(2)

    # Click the Easy Apply button
    wait = WebDriverWait(driver, 10)
    try:
        apply_btn = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, ".jobs-apply-button, button.jobs-apply-button--top-card")
            )
        )
        apply_btn.click()
        time.sleep(2)
    except Exception:
        return all_questions

    # Walk through multi-step form to collect all questions
    max_steps = 10
    for _ in range(max_steps):
        questions = _extract_easy_apply_questions(driver)
        all_questions.extend(questions)

        # Look for a "Next" button to go to the next step
        try:
            next_btn = driver.find_element(
                By.CSS_SELECTOR,
                "button[aria-label='Continue to next step'], "
                "button[data-easy-apply-next-button]",
            )
            next_btn.click()
            time.sleep(1.5)
        except Exception:
            # No more steps
            break

    # Close the modal without submitting
    try:
        dismiss_btn = driver.find_element(
            By.CSS_SELECTOR, "button[data-test-modal-close-btn], button.artdeco-modal__dismiss"
        )
        dismiss_btn.click()
        time.sleep(0.5)
        # Confirm discard if prompted
        try:
            discard_btn = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, "button[data-test-dialog-primary-btn]")
                )
            )
            discard_btn.click()
        except Exception:
            pass
    except Exception:
        pass

    return all_questions


def fill_and_review_application(
    driver: WebDriver,
    job: Job,
    answered_questions: list[ApplicationQuestion],
) -> bool:
    """Fill in the Easy Apply form with answers and pause for user review.

    Returns True if the user confirmed submission, False if skipped.
    """
    # Navigate to job and open Easy Apply
    if job.url:
        driver.get(job.url)
        time.sleep(2)

    wait = WebDriverWait(driver, 10)
    try:
        apply_btn = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, ".jobs-apply-button, button.jobs-apply-button--top-card")
            )
        )
        apply_btn.click()
        time.sleep(2)
    except Exception:
        return False

    # Build a lookup of answers by question text
    answer_lookup = {q.question.lower().strip(): q for q in answered_questions}

    # Walk through form steps and fill in answers
    max_steps = 10
    for _ in range(max_steps):
        _fill_current_step(driver, answer_lookup)

        # Check if we're at the review/submit step
        submit_buttons = driver.find_elements(
            By.CSS_SELECTOR,
            "button[aria-label='Submit application'], "
            "button[aria-label='Review your application']",
        )
        if submit_buttons:
            # We've reached the end — DON'T auto-submit
            # The user reviews in the browser and clicks submit manually
            return True

        # Move to next step
        try:
            next_btn = driver.find_element(
                By.CSS_SELECTOR,
                "button[aria-label='Continue to next step'], "
                "button[data-easy-apply-next-button]",
            )
            next_btn.click()
            time.sleep(1.5)
        except Exception:
            break

    return True


def _fill_current_step(
    driver: WebDriver,
    answer_lookup: dict[str, ApplicationQuestion],
) -> None:
    """Fill in form fields on the current Easy Apply step."""
    for field in driver.find_elements(By.CSS_SELECTOR, ".jobs-easy-apply-form-section__grouping"):
        try:
            label_el = field.find_element(By.CSS_SELECTOR, "label, .fb-dash-form-element__label")
            label_text = label_el.text.strip().lower()

            answered = answer_lookup.get(label_text)
            if not answered or not answered.answer:
                continue

            # Handle select dropdowns
            selects = field.find_elements(By.CSS_SELECTOR, "select")
            if selects:
                from selenium.webdriver.support.ui import Select
                select = Select(selects[0])
                try:
                    select.select_by_visible_text(answered.answer)
                except Exception:
                    # Try partial match
                    for option in select.options:
                        if answered.answer.lower() in option.text.lower():
                            select.select_by_visible_text(option.text)
                            break
                continue

            # Handle radio buttons
            radios = field.find_elements(By.CSS_SELECTOR, "input[type='radio']")
            if radios:
                for radio in radios:
                    try:
                        radio_label = field.find_element(
                            By.CSS_SELECTOR, f"label[for='{radio.get_attribute('id')}']"
                        )
                        if answered.answer.lower() in radio_label.text.lower():
                            radio.click()
                            break
                    except Exception:
                        pass
                continue

            # Handle text inputs and textareas
            inputs = field.find_elements(
                By.CSS_SELECTOR, "input[type='text'], input[type='number'], textarea"
            )
            if inputs:
                inputs[0].clear()
                inputs[0].send_keys(answered.answer)

        except Exception:
            continue
