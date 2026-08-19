from dataclasses import dataclass
from time import time
from uuid import uuid4
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright


EPROC_SEARCH_URL = "https://eprocure.gov.in/eprocure/app?page=FrontEndAdvancedSearch&service=page"
SESSION_TTL_SECONDS = 300


@dataclass
class EProcSession:
    playwright: object
    browser: object
    page: object
    created_at: float


sessions: dict[str, EProcSession] = {}


def _close_session(session_id: str) -> None:
    session = sessions.pop(session_id, None)
    if session:
        session.browser.close()
        session.playwright.stop()


def _cleanup_sessions() -> None:
    for session_id, session in list(sessions.items()):
        if time() - session.created_at > SESSION_TTL_SECONDS:
            _close_session(session_id)


def create_captcha_session(keyword: str) -> tuple[str, str]:
    _cleanup_sessions()
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(headless=True)
    page = browser.new_page(user_agent="Mozilla/5.0")
    page.goto(EPROC_SEARCH_URL, wait_until="domcontentloaded", timeout=30000)
    page.locator("#workItemTitle").fill(keyword)
    captcha_image = page.locator("#captchaImage").get_attribute("src")
    if not captcha_image:
        browser.close()
        playwright.stop()
        raise RuntimeError("eProcurement CAPTCHA could not be loaded")

    session_id = uuid4().hex
    sessions[session_id] = EProcSession(playwright, browser, page, time())
    return session_id, captcha_image


def verify_captcha_and_search(session_id: str, captcha: str) -> tuple[list[dict], str | None]:
    session = sessions.get(session_id)
    if not session or time() - session.created_at > SESSION_TTL_SECONDS:
        _close_session(session_id)
        return [], "Your verification session expired. Please request a new CAPTCHA."

    try:
        page = session.page
        page.locator("#captchaText").fill(captcha.strip())
        page.locator("#submit").click()
        page.wait_for_timeout(1500)

        body_text = page.locator("body").inner_text()
        if "Invalid Captcha" in body_text or "invalid captcha" in body_text.lower():
            return [], "The CAPTCHA did not match. Please request a new one."

        tenders = []
        for row in page.locator("table tr").all():
            cells = row.locator("td")
            if cells.count() < 5:
                continue
            values = [cells.nth(index).inner_text().strip() for index in range(cells.count())]
            links = row.locator("a")
            if not values[0].rstrip(".").isdigit() or links.count() == 0:
                continue
            tender_link = links.first.get_attribute("href")
            title = values[4] if len(values) > 4 else values[-1]
            tenders.append({
                "title": title,
                "department": values[-1] if len(values) > 5 else None,
                "deadline": values[2] if len(values) > 2 else None,
                "reference_number": title.split("[")[-1].rstrip("]") if "[" in title else None,
                "description": title,
                "source_url": urljoin(EPROC_SEARCH_URL, tender_link) if tender_link else None,
                "source_site": "eProcurement Govt of India",
                "portal_url": EPROC_SEARCH_URL,
            })
        return tenders, None
    finally:
        _close_session(session_id)
