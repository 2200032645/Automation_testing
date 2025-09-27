# src/main.py
import os
import time
from rich.console import Console
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, WebDriverException, TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
from src.reporter import PDFReporter
from src.utils import ensure_dirs

console = Console()

# URL choices for general testing
URLS = {
    '1': 'https://www.google.com',
    '2': 'https://www.wikipedia.org',
    '3': 'https://www.example.com/error'  # intentional failing path
}

# URL choices for the 6 input forms
FORM_TESTS = [
    {
        "name": "1 Input Form",
        "url": "https://httpbin.org/forms/post",
        "actions": [{"by": By.NAME, "locator": "custname", "value": "TestUser"}]
    },
    {
        "name": "2 Input Form",
        "url": "https://practicetestautomation.com/practice-test-login/",
        "actions": [
            {"by": By.ID, "locator": "username", "value": "student"},
            {"by": By.ID, "locator": "password", "value": "Password123"}
        ]
    },
    {
        "name": "3 Input Form",
        "url": "https://demoqa.com/text-box",
        "actions": [
            {"by": By.ID, "locator": "userName", "value": "Test User"},
            {"by": By.ID, "locator": "userEmail", "value": "test@example.com"},
            {"by": By.ID, "locator": "currentAddress", "value": "India"}
        ]
    },
    {
        "name": "4 Input Form",
        "url": "https://demo.seleniumeasy.com/input-form-demo.html",
        "actions": [
            {"by": By.NAME, "locator": "first_name", "value": "John"},
            {"by": By.NAME, "locator": "last_name", "value": "Doe"},
            {"by": By.NAME, "locator": "email", "value": "john@example.com"},
            {"by": By.NAME, "locator": "phone", "value": "9876543210"}
        ]
    },
    {
        "name": "5 Input Form",
        "url": "https://demoqa.com/automation-practice-form",
        "actions": [
            {"by": By.ID, "locator": "firstName", "value": "Alice"},
            {"by": By.ID, "locator": "lastName", "value": "Smith"},
            {"by": By.ID, "locator": "userEmail", "value": "alice@example.com"},
            {"by": By.ID, "locator": "userNumber", "value": "9876543210"},
            {"by": By.ID, "locator": "subjectsInput", "value": "Maths"}
        ]
    },
    {
        "name": "6 Input Form (OrangeHRM)",
        "url": "https://opensource-demo.orangehrmlive.com/web/index.php/auth/login",
        "special": "orangehrm"  # mark as special case
    }
]


def create_driver(headless=False):
    opts = webdriver.ChromeOptions()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1920,1080")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=opts)


def run_form_test(driver, test, screenshot_dir="reports/screenshots"):
    os.makedirs(screenshot_dir, exist_ok=True)
    try:
        driver.get(test["url"])
        time.sleep(2)

        # Special handling for OrangeHRM login
        if test.get("special") == "orangehrm":
            wait = WebDriverWait(driver, 10)
            username = wait.until(EC.presence_of_element_located((By.XPATH, "//input[@placeholder='Username']")))
            password = driver.find_element(By.XPATH, "//input[@placeholder='Password']")
            username.send_keys("Admin")
            password.send_keys("admin123")

            login_button = driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()

            # Verify Dashboard appears
            wait.until(EC.presence_of_element_located((By.XPATH, "//h6[text()='Dashboard']")))
            screenshot_path = os.path.join(screenshot_dir, "OrangeHRM.png")
            driver.save_screenshot(screenshot_path)
            return "Passed", "OrangeHRM login successful ✅", screenshot_path

        # Normal form handling
        for action in test.get("actions", []):
            elem = driver.find_element(action['by'], action['locator'])
            elem.send_keys(action['value'])

        screenshot_path = os.path.join(screenshot_dir, f"{test['name'].replace(' ', '_')}.png")
        driver.save_screenshot(screenshot_path)
        return "Passed", f"{test['name']} filled successfully ✅", screenshot_path

    except (NoSuchElementException, WebDriverException, TimeoutException) as e:
        screenshot_path = os.path.join(screenshot_dir, f"{test['name'].replace(' ', '_')}_error.png")
        driver.save_screenshot(screenshot_path)
        return "Failed", str(e), screenshot_path


def main():
    ensure_dirs(['reports/screenshots'])
    driver = create_driver(headless=False)
    reporter = PDFReporter(output_dir='reports')
    console.rule("[bold green]Web Automation Tester[/bold green]")

    try:
        while True:
            choice = input("Enter choice (1,2,3,form) or 'end': ").strip().lower()
            if choice == 'end':
                break
            elif choice in URLS:
                url = URLS[choice]
                console.print(f"⏳ Testing {url} ...")
                try:
                    driver.get(url)
                    time.sleep(2)  # small wait
                    screenshot_path = f"reports/screenshots/{choice}.png"
                    driver.save_screenshot(screenshot_path)
                    reporter.add_result(url, "Passed", f"{url} loaded successfully ✅", screenshot_path)
                    console.print(f"[bold green]Passed[/bold green] — {url} loaded successfully ✅")
                except Exception as e:
                    screenshot_path = f"reports/screenshots/{choice}_error.png"
                    driver.save_screenshot(screenshot_path)
                    reporter.add_result(url, "Failed", str(e), screenshot_path)
                    console.print(f"[bold red]Failed[/bold red] — {str(e)}")
            elif choice == 'form':
                for test in FORM_TESTS:
                    console.print(f"⏳ Running {test['name']} ...")
                    status, message, screenshot = run_form_test(driver, test)
                    reporter.add_result(test["url"], status, message, screenshot)
                    console.print(f"[bold]{status}[/bold] — {message}")
                    time.sleep(1)
            else:
                console.print("[red]Invalid choice[/red]")

    finally:
        driver.quit()
        if reporter.has_results():
            reporter.generate_pdf()
        console.print("[bold blue]Done.[/bold blue]")


if __name__ == '__main__':
    main()
