from __future__ import annotations

import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from ..config import get_linkedin_credentials

LOGIN_URL = "https://www.linkedin.com/login"


def create_driver(headless: bool = False) -> webdriver.Chrome:
    """Create a Chrome WebDriver instance."""
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1920,1080")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])

    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def login(driver: webdriver.Chrome) -> None:
    """Log in to LinkedIn with credentials from environment."""
    email, password = get_linkedin_credentials()

    driver.get(LOGIN_URL)
    wait = WebDriverWait(driver, 15)

    email_field = wait.until(EC.presence_of_element_located((By.ID, "username")))
    email_field.clear()
    email_field.send_keys(email)

    password_field = driver.find_element(By.ID, "password")
    password_field.clear()
    password_field.send_keys(password)

    submit = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
    submit.click()

    # Wait for login to complete — look for the feed or nav bar
    wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, ".global-nav, .feed-identity-module")
        )
    )

    # Brief pause to let the page settle
    time.sleep(2)
