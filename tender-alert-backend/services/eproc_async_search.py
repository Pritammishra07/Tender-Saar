from time import time
from urllib.parse import urljoin
from uuid import uuid4

from playwright.async_api import async_playwright


PORTAL_CONFIG = {
    "eProcurement Govt of India": {
        "search_url": "https://eprocure.gov.in/eprocure/app?page=FrontEndAdvancedSearch&service=page",
        "source_site": "eProcurement Govt of India",
    },
    "CPPP ePublishing": {
        "search_url": "https://eprocure.gov.in/epublish/app?page=FrontEndAdvancedSearch&service=page",
        "source_site": "CPPP ePublishing",
    },
    "CPWD eTendering": {
        "search_url": "https://etenders.gov.in/eprocure/app?page=FrontEndAdvancedSearch&service=page",
        "source_site": "CPWD eTendering",
    },
    "Defence eProcurement": {
        "search_url": "https://defproc.gov.in/nicgep/app?page=FrontEndAdvancedSearch&service=page",
        "source_site": "Defence eProcurement",
    },
}
DEFAULT_PORTAL = "eProcurement Govt of India"
SESSION_TTL_SECONDS = 300
sessions: dict[str, dict] = {}


async def _close_session(session_id: str) -> None:
    session = sessions.pop(session_id, None)
    if session:
        await session["browser"].close()
        await session["playwright"].stop()


async def _cleanup_sessions() -> None:
    for session_id, session in list(sessions.items()):
        if time() - session["created_at"] > SESSION_TTL_SECONDS:
            await _close_session(session_id)


async def create_captcha_session(keyword: str, portal: str | None = None) -> tuple[str, str]:
    await _cleanup_sessions()
    config = PORTAL_CONFIG.get(portal or DEFAULT_PORTAL)
    if not config:
        raise ValueError("Unsupported procurement portal")
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=True)
    page = await browser.new_page(user_agent="Mozilla/5.0")
    try:
        await page.goto(config["search_url"], wait_until="domcontentloaded", timeout=30000)
        await page.locator("#workItemTitle").fill(keyword)
        captcha_image = await page.locator("#captchaImage").get_attribute("src")
        if not captcha_image:
            raise RuntimeError("eProcurement CAPTCHA could not be loaded")

        session_id = uuid4().hex
        sessions[session_id] = {
            "playwright": playwright,
            "browser": browser,
            "page": page,
            "created_at": time(),
            "config": config,
        }
        return session_id, urljoin(config["search_url"], captcha_image)
    except Exception:
        await browser.close()
        await playwright.stop()
        raise


async def verify_captcha_and_search(session_id: str, captcha: str) -> tuple[list[dict], str | None]:
    session = sessions.get(session_id)
    if not session or time() - session["created_at"] > SESSION_TTL_SECONDS:
        await _close_session(session_id)
        return [], "Your verification session expired. Please request a new CAPTCHA."

    try:
        page = session["page"]
        config = session["config"]
        await page.locator("#captchaText").fill(captcha.strip())
        await page.locator("#submit").click()
        await page.wait_for_timeout(1500)
        body_text = await page.locator("body").inner_text()
        if "invalid captcha" in body_text.lower():
            return [], "The CAPTCHA did not match. Please request a new one."

        tenders = []
        for row in await page.locator("table tr").all():
            cells = row.locator("td")
            cell_count = await cells.count()
            if cell_count < 5:
                continue
            values = [(await cells.nth(index).inner_text()).strip() for index in range(cell_count)]
            links = row.locator("a")
            if not values[0].rstrip(".").isdigit() or await links.count() == 0:
                continue
            tender_link = await links.first.get_attribute("href")
            title = values[4] if len(values) > 4 else values[-1]
            tenders.append({
                "title": title,
                "department": values[-1] if len(values) > 5 else None,
                "deadline": values[2] if len(values) > 2 else None,
                "reference_number": title.split("[")[-1].rstrip("]") if "[" in title else None,
                "description": title,
                "source_url": urljoin(config["search_url"], tender_link) if tender_link else None,
                "source_site": config["source_site"],
                "portal_url": config["search_url"],
            })
        return tenders, None
    finally:
        await _close_session(session_id)
