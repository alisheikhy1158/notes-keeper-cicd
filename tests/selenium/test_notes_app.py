"""Selenium functional tests for the Notes Keeper web application."""
import uuid

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def add_note(driver, title, content):
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "content").send_keys(content)
    driver.find_element(By.ID, "add-btn").click()


def note_titles(driver):
    return [el.text for el in driver.find_elements(By.CLASS_NAME, "note-title")]


def test_home_page_loads(driver, base_url):
    """TC1: Home page opens with the correct title, heading and form."""
    driver.get(base_url + "/")
    assert driver.title == "Notes Keeper"
    assert driver.find_element(By.ID, "page-title").text == "Notes Keeper"
    assert driver.find_element(By.ID, "note-form").is_displayed()


def test_add_note(driver, base_url):
    """TC2: A new note is saved in the DB and shown in the list."""
    title = f"Selenium note {uuid.uuid4().hex[:8]}"
    driver.get(base_url + "/")
    add_note(driver, title, "Created by an automated Selenium test")

    flash = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, "flash-message"))
    )
    assert "Note added successfully" in flash.text
    assert title in note_titles(driver)

    # Reload the page to prove the note came from the database, not the browser
    driver.refresh()
    assert title in note_titles(driver)


def test_empty_title_shows_error(driver, base_url):
    """TC3: Submitting without a title is rejected with an error message."""
    driver.get(base_url + "/")
    count_before = int(driver.find_element(By.ID, "note-count").text)
    add_note(driver, "", "content without a title")

    flash = driver.find_element(By.ID, "flash-message")
    assert "Title is required" in flash.text
    assert int(driver.find_element(By.ID, "note-count").text) == count_before


def test_delete_note(driver, base_url):
    """TC4: A note can be deleted and disappears from the list."""
    title = f"Delete me {uuid.uuid4().hex[:8]}"
    driver.get(base_url + "/")
    add_note(driver, title, "temporary note")
    assert title in note_titles(driver)

    note = driver.find_element(
        By.XPATH, f"//h3[@class='note-title' and text()='{title}']/parent::div"
    )
    note.find_element(By.CLASS_NAME, "delete-btn").click()

    flash = driver.find_element(By.ID, "flash-message")
    assert "Note deleted" in flash.text
    assert title not in note_titles(driver)
