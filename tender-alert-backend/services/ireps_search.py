
import asyncio
import base64
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import time
from urllib.parse import urljoin
from uuid import uuid4
from datetime import datetime, timedelta

from playwright.sync_api import Browser, Playwright, sync_playwright

IREPS_ROOT = "https://www.ireps.gov.in/"
IREPS_HOME = "https://www.ireps.gov.in/ireps.html"
IREPS_GUEST = "https://www.ireps.gov.in/epsn/anonymSearch.do?searchParam=showPageClosed&language=en"
SESSION_TTL_SECONDS = 300
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ireps-playwright")
_lock = threading.Lock()
_playwright: Playwright | None = None
_browser: Browser | None = None
_sessions: dict[str, dict] = {}
DEBUG_DIR = Path(__file__).resolve().parents[1] / "debug"


def _save_post_otp_debug(page) -> None:
    DEBUG_DIR.mkdir(exist_ok=True)
    for index, frame in enumerate(page.frames):
        try:
            (DEBUG_DIR / f"last_ireps_post_otp_frame_{index}.html").write_text(
                frame.content(), encoding="utf-8"
            )
        except Exception:
            continue


def _find_search_input(page):
    """Return (frame, locator) for IREPS' current advanced-search control."""
    fallback = None
    for frame in page.frames:
        candidates = frame.locator("input[type='text'], input[type='search'], textarea")
        for index in range(candidates.count()):
            item = candidates.nth(index)
            try:
                if not item.is_visible():
                    continue
            except Exception:
                continue
            signature = " ".join(filter(None, [
                item.get_attribute("name"), item.get_attribute("id"),
                item.get_attribute("placeholder"), item.get_attribute("title"),
                item.get_attribute("aria-label"),
            ])).lower()
            if any(token in signature for token in (
                "tender", "work", "item", "keyword", "description", "search", "title"
            )):
                return frame, item
            if fallback is None and not any(token in signature for token in (
                "captcha", "mobile", "phone", "otp", "verification"
            )):
                fallback = (frame, item)
    return fallback


def _open_search_form(page) -> None:
    """Follow the post-OTP tender/advanced-search action when IREPS shows a menu first."""
    pattern = re.compile(r"advanced\s*search|search\s*(?:for\s*)?tenders?|tender\s*search", re.I)
    for frame in page.frames:
        controls = frame.locator("a, button, input[type='button'], input[type='submit']")
        for index in range(controls.count()):
            control = controls.nth(index)
            marker = " ".join(filter(None, [
                control.inner_text().strip(), control.get_attribute("value"),
                control.get_attribute("title"), control.get_attribute("aria-label"),
            ]))
            if pattern.search(marker):
                control.click(timeout=10_000)
                page.wait_for_timeout(1_000)
                return


def _ensure_browser() -> None:
    global _playwright, _browser
    with _lock:
        if _browser and _browser.is_connected():
            return
        _playwright = sync_playwright().start()
        _browser = _playwright.chromium.launch(headless=True)


def _cleanup() -> None:
    for session_id, session in list(_sessions.items()):
        if time() - session["created_at"] > SESSION_TTL_SECONDS:
            session["context"].close()
            _sessions.pop(session_id, None)


def _request_otp(keyword: str, mobile: str) -> tuple[str, str]:
    if not re.fullmatch(r"[6-9]\d{9}", mobile):
        raise ValueError("Enter a valid 10-digit Indian mobile number")
    _ensure_browser()
    _cleanup()
    # Keep Playwright's complete Chromium user agent. IREPS rejects the
    # abbreviated "Mozilla/5.0" agent used previously during session setup.
    context = _browser.new_context()  # type: ignore[union-attr]
    page = context.new_page()
    try:
        # A fresh context needs an EPSN bootstrap request before the static
        # homepage can initialize that server-side session. The verified
        # official sequence is guest (ADM.004/bootstrap) -> homepage -> guest.
        page.goto(IREPS_GUEST, wait_until="domcontentloaded", timeout=30_000)
        page.goto(IREPS_HOME, wait_until="load", timeout=30_000)
        # Homepage scripts finish establishing the guest-routing session after
        # the DOM event. The official browser flow needs this short settle.
        page.wait_for_timeout(2_000)
        page.goto(IREPS_GUEST, wait_until="domcontentloaded", timeout=30_000)
        initial_body = page.locator("body").inner_text(timeout=10_000)
        if re.search(r"ADM\.004|session has expired", initial_body, re.I):
            raise RuntimeError("IREPS did not establish a valid guest-search session")
        page.locator("#ccode").select_option("91")
        page.locator("#mobileNo").fill(mobile)
        captcha = page.locator("#imgCaptcha")
        captcha.wait_for(state="visible", timeout=15_000)
        page.wait_for_function("() => document.querySelector('#imgCaptcha')?.src?.startsWith('data:image')", timeout=15_000)
        image = "data:image/png;base64," + base64.b64encode(captcha.screenshot(type="png")).decode("ascii")
        session_id = uuid4().hex
        _sessions[session_id] = {"context": context, "page": page, "keyword": keyword, "created_at": time()}
        return session_id, image
    except Exception:
        context.close()
        raise


def _send_otp(session_id: str, captcha: str) -> str | None:
    _cleanup()
    session = _sessions.get(session_id)
    if not session:
        return "Your IREPS verification session expired. Request a new CAPTCHA."
    page = session["page"]
    messages = session.setdefault("dialog_messages", [])
    messages.clear()

    def handle_dialog(dialog):
        messages.append(dialog.message)
        dialog.dismiss()

    if not session.get("dialog_handler_attached"):
        page.on("dialog", handle_dialog)
        session["dialog_handler_attached"] = True
    page.locator("#verification").fill(captcha.strip())
    page.locator("input[value='Get OTP']").click()
    try:
        page.wait_for_function("() => getComputedStyle(document.querySelector('#alcS')).display !== 'none'", timeout=15_000)
        return None
    except Exception:
        message = " ".join(messages)
        return message or "IREPS did not confirm that an OTP was sent. Refresh the CAPTCHA and try again."


def _refresh_captcha(session_id: str) -> tuple[str | None, str | None]:
    """Refresh CAPTCHA inside the retained official IREPS browser session."""
    _cleanup()
    session = _sessions.get(session_id)
    if not session:
        return None, "Your IREPS verification session expired. Start again."
    page = session["page"]
    try:
        captcha = page.locator("#imgCaptcha")
        old_src = captcha.get_attribute("src") or ""
        page.locator("#refresh").click()
        page.wait_for_function(
            "oldSrc => { const image = document.querySelector('#imgCaptcha'); "
            "return image && image.src && image.src !== oldSrc; }",
            arg=old_src,
            timeout=15_000,
        )
        image = "data:image/png;base64," + base64.b64encode(
            captcha.screenshot(type="png")
        ).decode("ascii")
        return image, None
    except Exception as error:
        return None, f"IREPS could not refresh the CAPTCHA: {error}"


def _verify_otp(session_id: str, otp: str, captcha: str | None = None) -> tuple[list[dict], str | None, str | None]:
    _cleanup()
    session = _sessions.get(session_id)
    if not session:
        return [], "Your IREPS verification session expired. Request a new OTP.", None
    page = session["page"]
    keyword = session["keyword"]
    try:
        messages = session.setdefault("dialog_messages", [])
        messages.clear()
        # IREPS validates the CAPTCHA again when Proceed submits the guest
        # login form. Refill it because the Get OTP response can redraw/reset
        # this field while keeping the same browser session.
        if captcha and page.locator("#verification").count():
            page.locator("#verification").fill(captcha.strip())
        page.locator("input[name='otp'], #otp").first.fill(otp.strip())
        # Follow the portal's real button path. Its onclick sets activity to
        # submitOTP; the button's native default submission then includes the
        # same submit control/Struts fields as a human browser interaction.
        page.locator("input[value='Proceed']").click()
        try:
            page.wait_for_load_state("domcontentloaded", timeout=20_000)
            # Wait for the destination document, not the brief interval where
            # the old DOM has been detached during navigation.
            page.wait_for_timeout(750)
        except Exception:
            pass

        guest_form_returned = (
            page.locator("form[name='guestLogonForm']").count() > 0
            or page.locator("#otp").count() > 0
        )
        if guest_form_returned:
            _save_post_otp_debug(page)
            portal_message = " ".join(messages).strip()
            return [], portal_message or (
                "IREPS rejected the OTP/CAPTCHA and returned to its guest login page. "
                "Request a fresh CAPTCHA and enter today's valid OTP."
            ), keyword

        body = page.locator("body").inner_text(timeout=5_000)
        portal_message = " ".join(messages)
        if re.search(r"invalid|incorrect|wrong|expired|exceeded", f"{portal_message} {body}", re.I):
            return [], portal_message or "The IREPS OTP was rejected.", keyword

               # Open the "Custom Search" panel using IREPS' actual control (found
        # from a saved debug snapshot) instead of guessing at a label.
        custom_search_btn = None
        for frame in page.frames:
            candidate = frame.locator("input[name='submit'][value='Custom Search']")
            if candidate.count() > 0:
                custom_search_btn = (frame, candidate.first)
                break

        if custom_search_btn is None:
            _save_post_otp_debug(page)
            return [], "IREPS verified the OTP, but its 'Custom Search' control could not be found.", keyword

        search_frame, custom_btn = custom_search_btn
        custom_btn.click(timeout=10_000, force=True)

        # This button toggles hidden rows via inline JS (no page navigation),
        # so wait for the field itself rather than a load event.
        search_input = search_frame.locator("#searchtext")
        try:
            search_input.wait_for(state="visible", timeout=8_000)
        except Exception:
            _save_post_otp_debug(page)
            return [], "IREPS opened Custom Search, but the keyword field never appeared.", keyword

       
                # "Name Of Work" (value=2) is the closest match to a free-text
        # keyword search among IREPS' four Search Criteria options.
        search_frame.locator("select[name='searchOption']").select_option("2")
        
        search_frame.locator(
        "select[name='searchOptorOption']"
        ).select_option("2")

        search_input.fill("")
        search_input.fill(keyword)


        # The 'Custom Search' toggle resets Railway/PU to a blank
        # "---Select---" state. That field is required (marked with *), so
        # editSearch() silently blocks the submit unless we reselect it.
        railway_zone = search_frame.locator("select[name='railwayZone']")
        if railway_zone.count() > 0:
            railway_zone.select_option("-1")

        today = datetime.now()
        end_date = today + timedelta(days=45)

        search_frame.locator("select[name='selectDate']").select_option(
        "TENDER_OPENING_DATE"
        )

        search_frame.locator("input[name='dateFrom']").evaluate(
        "(element, value) => element.value = value",
        today.strftime("%d/%m/%Y"),
        )

        search_frame.locator("input[name='dateTo']").evaluate(
        "(element, value) => element.value = value",
        end_date.strftime("%d/%m/%Y"),
    )


        show_results = search_frame.locator("input[type='submit'][value='Show Results']")
        try:
            show_results.first.wait_for(state="visible", timeout=5_000)
            show_results.first.click(timeout=10_000, force=True)
        except Exception:
            search_input.press("Enter")

        page.wait_for_load_state("domcontentloaded", timeout=20_000)
        page.wait_for_timeout(1_000)
        _save_post_otp_debug(page)


        tenders = []
        seen_refs = set()
        max_pages = 10  # safety cap so a stuck "Next" loop can't run forever

        for _ in range(max_pages):
            for result_frame in page.frames:
                for row in result_frame.locator("table tr").all():
                    cells = row.locator("td")
                    values = [cells.nth(i).inner_text().strip() for i in range(cells.count())]
                    if len(values) < 3:
                        continue
                    joined = " ".join(values)
                    normalized_text = " ".join(joined.casefold().split())
                    search_terms = [
                        term
                        for term in re.findall(r"[a-z0-9]+", keyword.casefold())
                        if len(term) >= 3
                    ]
                    date_match = re.search(
                        r"\b\d{1,2}[-/]\w{2,3}[-/]\d{4}\s+\d{1,2}:\d{2}\s*(?:AM|PM)?",
                        joined,
                        re.I,
                    )

                    links = row.locator("a")

                    if (
                        not date_match
                        or not search_terms
                        or not any(term in normalized_text for term in search_terms)
                    ):
                        continue

                    department = values[0]
                    ref = values[1]
                    title = values[2]
                    if ref in seen_refs:
                        continue
                    seen_refs.add(ref)
                    href = links.first.get_attribute("href") if links.count() else None
                    tenders.append({
                        "title": title, 
                        "department": department,
                        "deadline": date_match.group(0), 
                        "reference_number": ref,
                        "description": joined,
                        "source_url": (
                            urljoin(result_frame.url, href)
                            if href and href != "#"
                            else result_frame.url
                        ),
                        "source_site": "Indian Railways IREPS", 
                        "portal_url": IREPS_ROOT, 
                        "live": True,
                    })

            next_button = page.get_by_text("Next", exact=False)
            try:
                if next_button.count() == 0 or not next_button.first.is_visible():
                    break
                next_button.first.click(timeout=5_000)
                page.wait_for_load_state("domcontentloaded", timeout=15_000)
                page.wait_for_timeout(1_000)
            except Exception:
                break

        return tenders, None, keyword
    finally:
        session["context"].close()
        _sessions.pop(session_id, None)


async def request_ireps_otp(keyword: str, mobile: str):
    return await asyncio.get_running_loop().run_in_executor(_executor, _request_otp, keyword, mobile)


async def send_ireps_otp(session_id: str, captcha: str):
    return await asyncio.get_running_loop().run_in_executor(_executor, _send_otp, session_id, captcha)


async def refresh_ireps_captcha(session_id: str):
    return await asyncio.get_running_loop().run_in_executor(_executor, _refresh_captcha, session_id)


async def verify_ireps_otp(session_id: str, otp: str, captcha: str | None = None):
    return await asyncio.get_running_loop().run_in_executor(_executor, _verify_otp, session_id, otp, captcha)
