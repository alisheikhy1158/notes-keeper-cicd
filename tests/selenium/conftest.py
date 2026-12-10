import os
import time
import urllib.request

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

APP_URL = os.environ.get("APP_URL", "http://notes-app:5000").rstrip("/")
CHROME_BIN = os.environ.get("CHROME_BIN", "/usr/bin/chromium")
CHROMEDRIVER_PATH = os.environ.get("CHROMEDRIVER_PATH", "/usr/bin/chromedriver")


def wait_for_app(url, timeout=90):
    """Block until the app's /health endpoint answers 200."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(3)
    raise RuntimeError(f"Application at {url} did not become healthy in {timeout}s")


@pytest.fixture(scope="session")
def base_url():
    wait_for_app(APP_URL)
    return APP_URL


@pytest.fixture
def driver():
    options = Options()
    options.binary_location = CHROME_BIN
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,900")
    drv = webdriver.Chrome(service=Service(CHROMEDRIVER_PATH), options=options)
    drv.implicitly_wait(5)
    yield drv
    drv.quit()
