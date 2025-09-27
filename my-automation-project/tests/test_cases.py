# tests/test_cases.py
import os, time
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, WebDriverException

def run_test(driver, url, screenshot_dir="reports/screenshots"):
    os.makedirs(screenshot_dir, exist_ok=True)
    try:
        driver.get(url)
        driver.implicitly_wait(3)
        # Basic check
        driver.find_element(By.TAG_NAME, "body")

        # Intentional failing condition for "error" test
        if "error" in url:
            driver.find_element(By.ID, "nonExistentElement123")

        return "Passed", "Page loaded and checks OK.", None

    except NoSuchElementException as e:
        timestamp = int(time.time())
        path = os.path.join(screenshot_dir, f"failure_{timestamp}.png")
        driver.save_screenshot(path)
        return "Failed", f"Element not found: {e}", path

    except WebDriverException as e:
        timestamp = int(time.time())
        path = os.path.join(screenshot_dir, f"webdriver_{timestamp}.png")
        try:
            driver.save_screenshot(path)
        except Exception:
            path = None
        return "Failed", f"WebDriver error: {e}", path

    except Exception as e:
        timestamp = int(time.time())
        path = os.path.join(screenshot_dir, f"error_{timestamp}.png")
        try:
            driver.save_screenshot(path)
        except Exception:
            path = None
        return "Failed", f"Unexpected error: {e}", path
