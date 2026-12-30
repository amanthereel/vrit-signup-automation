"""End-to-end signup automation for https://authorized-partner.vercel.app (Selenium + Python)."""
import json
import logging
import random
import re
import secrets
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import ElementClickInterceptedException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = "https://authorized-partner.vercel.app/register"
MAIL_API = "https://api.guerrillamail.com/ajax.php"  # disposable inbox for the verification code
TIMEOUT = 30
OUT = Path(__file__).resolve().parent / "output"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("signup")


# ---------- disposable email ----------
def api(function, **params):
    query = urllib.parse.urlencode({"f": function, **params})
    request = urllib.request.Request(f"{MAIL_API}?{query}",
                                     headers={"User-Agent": "Mozilla/5.0 signup-automation"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.load(response)


def create_inbox():
    result = api("get_email_address")
    return result["email_addr"], result["sid_token"]


def wait_for_code(sid_token, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        for item in api("check_email", seq=0, sid_token=sid_token).get("list", []):
            if "guerrillamail" in item.get("mail_from", ""):
                continue  # the service's own welcome message
            mail = api("fetch_email", email_id=item["mail_id"], sid_token=sid_token)
            for part in (mail.get("mail_body"), mail.get("mail_subject")):
                text = re.sub(r"<style.*?</style>|<[^>]+>", " ", part or "", flags=re.S)
                match = re.search(r"(?<![#\w])\d{6}(?!\w)", text)
                if match:
                    return match.group()
        time.sleep(5)
    raise TimeoutError("No verification code arrived")


# ---------- browser helpers ----------
class Page:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, TIMEOUT)

    def find(self, locator, condition=EC.visibility_of_element_located):
        return self.wait.until(condition(locator))

    def click(self, locator):
        element = self.find(locator, EC.element_to_be_clickable)
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        try:
            element.click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", element)

    def type(self, name, value):
        element = self.find((By.NAME, name))
        element.clear()
        element.send_keys(value)

    def button(self, text):
        self.click((By.XPATH, f"//button[normalize-space()='{text}']"))

    def heading(self, text):
        self.find((By.XPATH, f"//*[self::h2 or self::h3][contains(., '{text}')]"))
        log.info("Reached: %s", text)
        name = re.sub(r"\W+", "_", text).lower()
        self.driver.save_screenshot(str(OUT / f"{name}.png"))

    def by_label(self, label):
        element = self.find((By.XPATH, f"//label[normalize-space()='{label}']"))
        return (By.ID, element.get_attribute("for"))

    def check(self, label):
        locator = self.by_label(label)
        if self.find(locator).get_attribute("aria-checked") != "true":
            self.click(locator)
        self.wait.until(lambda d: d.find_element(*locator).get_attribute("aria-checked") == "true")

    def multi_select(self, label, options):
        trigger = self.by_label_sibling(label)
        self.click(trigger)
        popup = self.find(trigger).get_attribute("aria-controls")
        for option in options:
            self.click((By.XPATH, f"(//*[@id='{popup}']//*[normalize-space(.)='{option}'])[last()]"))
        self.find((By.TAG_NAME, "body")).send_keys(Keys.ESCAPE)

    def by_label_sibling(self, label):
        return (By.XPATH, f"//label[normalize-space()='{label}']/following::button[@role='combobox'][1]")


# ---------- signup steps ----------
def make_documents(driver):
    """Create two real PNG images to upload as the business documents."""
    paths = []
    for name in ("company_registration.png", "education_certificate.png"):
        path = OUT / name
        driver.save_screenshot(str(path))
        paths.append(str(path))
    return paths


def signup(page):
    run_id = secrets.token_hex(3)
    password = f"Qa!{secrets.token_hex(5)}9Z"
    email, inbox = create_inbox()
    log.info("Test account: %s", email)

    page.driver.get(BASE_URL)
    page.heading("Register Your Agency")
    page.click((By.ID, "remember"))
    page.button("Continue")

    page.heading("Provide your personal details")
    page.type("firstName", "Test")
    page.type("lastName", "Candidate")
    page.type("email", email)
    prefix = random.choice(["980", "981", "984", "985", "986"])  # real Nepali mobile prefixes
    page.type("phoneNumber", f"{prefix}{random.randint(0, 9999999):07d}")
    page.type("password", password)
    page.type("confirmPassword", password)
    page.button("Next")

    page.heading("Email Verification code")
    page.find((By.CSS_SELECTOR, "input[data-input-otp]"),
              EC.presence_of_element_located).send_keys(wait_for_code(inbox))
    page.button("Verify Code")

    page.heading("About your Agency")
    page.type("agency_name", f"QA Agency {run_id}")
    page.type("role_in_agency", "Manager")
    page.type("agency_email", f"agency.{run_id}@example.com")
    page.type("agency_website", f"qa-{run_id}.example.com")
    page.type("agency_address", "Kathmandu, Nepal")
    page.multi_select("Region of Operation", ["India", "New Zealand"])
    page.button("Next")

    page.heading("Experience and Performance Metrics")
    page.click(page.by_label("Years of Experience"))
    page.click((By.XPATH, "//*[@role='option'][normalize-space(.)='5 years']"))
    page.type("number_of_students_recruited_annually", "100")
    page.type("focus_area", "Undergraduate admissions to Canada")
    page.type("success_metrics", "90")
    page.check("Career Counseling")
    page.check("Admission Applications")
    page.button("Next")

    page.heading("Provide Business Details")
    page.type("business_registration_number", str(random.randint(10**6, 10**7 - 1)))
    page.multi_select("Preferred Countries", ["India", "New Zealand"])
    page.check("Universities")
    page.check("Colleges")
    page.type("certification_details", "ICEF Certified Education Agent")
    # the form has two upload boxes, so send one file to each
    file_inputs = (By.CSS_SELECTOR, "input[type='file']")
    for index, path in enumerate(make_documents(page.driver)):
        page.find(file_inputs, EC.presence_of_element_located)
        boxes = page.driver.find_elements(*file_inputs)
        boxes[min(index, len(boxes) - 1)].send_keys(path)
        prefix = Path(path).name.split("_")[0]
        page.find((By.XPATH, f"//*[contains(text(), '{prefix}_')]"))
        log.info("Uploaded %s", Path(path).name)
    page.button("Submit")

    page.find(
        (By.XPATH, "//h2[normalize-space()='My Profile'] | //*[normalize-space()='Logout']"))
    page.driver.save_screenshot(str(OUT / "signup_success.png"))


def main():
    OUT.mkdir(exist_ok=True)
    driver = webdriver.Chrome()
    try:
        driver.maximize_window()
        signup(Page(driver))
        log.info("PASS: signup completed")
        return 0
    except Exception:
        log.exception("FAIL: signup did not complete")
        driver.save_screenshot(str(OUT / "failure.png"))
        (OUT / "failure.html").write_text(driver.page_source, encoding="utf-8")
        return 1
    finally:
        caps = driver.capabilities
        log.info("Chrome %s | ChromeDriver %s", caps.get("browserVersion"),
                 caps.get("chrome", {}).get("chromedriverVersion", "").split(" ")[0])
        driver.quit()


if __name__ == "__main__":
    sys.exit(main())