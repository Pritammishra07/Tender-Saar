import asyncio
import base64
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import time
from urllib.parse import urljoin
from uuid import uuid4

from playwright.sync_api import sync_playwright

PORTAL_CONFIG = {
    "eProcurement Govt of India": {"search_url": "https://eprocure.gov.in/eprocure/app?page=FrontEndAdvancedSearch&service=page", "source_site": "eProcurement Govt of India"},
    "CPPP ePublishing": {"search_url": "https://eprocure.gov.in/epublish/app?page=FrontEndAdvancedSearch&service=page", "source_site": "CPPP ePublishing"},
    "CPWD eTendering": {"search_url": "https://etenders.gov.in/eprocure/app?page=FrontEndAdvancedSearch&service=page", "source_site": "CPWD eTendering"},
    "Defence eProcurement": {"search_url": "https://defproc.gov.in/nicgep/app?page=FrontEndAdvancedSearch&service=page", "source_site": "Defence eProcurement"},
}
DEFAULT_PORTAL = "eProcurement Govt of India"
SESSION_TTL_SECONDS = 300
DETAIL_SESSION_TTL_SECONDS = 1800
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="nic-captcha-playwright")
_playwright = None
_browser = None
_sessions: dict[str, dict] = {}
_document_cache: dict[str, tuple[float, bytes]] = {}
_detail_tokens: dict[str, dict] = {}
DEBUG_RESULT_PATH = Path(__file__).resolve().parents[1] / "debug" / "last_eproc_result.html"


def _save_debug_result(page):
    DEBUG_RESULT_PATH.parent.mkdir(exist_ok=True)
    DEBUG_RESULT_PATH.write_text(page.content(), encoding="utf-8")


def _extract_result_page(page, config: dict, seen_urls: set[str]) -> list[dict]:
    tenders = []
    date_pattern = re.compile(r"\b\d{1,2}[-/]\w{2,9}[-/]\d{4}(?:\s+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?)?\b", re.I)
    for table in page.locator("table").all():
        headers = []
        for row in table.locator("tr").all():
            if row.locator("tr").count() > 0:
                continue
            cells = row.locator("td")
            values = [" ".join(cells.nth(index).inner_text().split()) for index in range(cells.count())]
            if not values:
                continue
            joined = " ".join(values)
            if re.search(r"closing\s+date|bid\s+submission", joined, re.I) and not date_pattern.search(joined):
                headers = [value.lower() for value in values]
                continue
            deadlines = [match for match in date_pattern.finditer(joined) if ":" in match.group(0)]
            links = row.locator("a[href]")
            if len(values) < 3 or not deadlines or links.count() == 0:
                continue

            def value_for(*labels):
                for index, header in enumerate(headers):
                    if any(label in header for label in labels) and index < len(values):
                        return values[index]
                return None

            tender_link = next((link for link in links.all()
                                if re.search(r"service=direct|component=", link.get_attribute("href") or "", re.I)), None)
            if tender_link is None:
                continue
            href = tender_link.get_attribute("href")
            source_url = urljoin(config["search_url"], href) if href else None
            if not source_url or source_url in seen_urls:
                continue
            seen_urls.add(source_url)
            title = " ".join(tender_link.inner_text().split()).strip("[] ")
            identity_cell = value_for("tender title", "work/item title", "title", "description") or ""
            remainder = identity_cell.replace(" ".join(tender_link.inner_text().split()), "", 1)
            identities = [part.strip() for part in re.findall(r"\[([^\]]+)\]", remainder) if part.strip()]
            reference = " | ".join(identities) or None
            closing_date = value_for("closing date", "bid submission end") or deadlines[-1].group(0)
            published_date = value_for("published date")
            opening_date = value_for("opening date", "bid opening")
            tenders.append({"title": title,
                            "department": value_for("organisation", "organization", "department"),
                            "deadline": closing_date,
                            "reference_number": reference,
                            "description": title, "source_url": source_url,
                            "key_points": {"bid_end_date": closing_date, "bid_opening_date": opening_date,
                                           "published_date": published_date},
                            "source_site": config["source_site"], "portal_url": config["search_url"], "live": True})
    return tenders


def _next_results_link(page, visited: set[str]):
    for link in page.locator("a[href]").all():
        href = link.get_attribute("href") or ""
        title = link.get_attribute("title") or ""
        text = " ".join(link.inner_text().split())
        images = link.locator("img")
        image_alt = (images.first.get_attribute("alt") or "") if images.count() else ""
        marker = " ".join((text, title, image_alt)).strip()
        absolute = urljoin(page.url, href)
        if absolute not in visited and re.search(r"\bnext(?:\s+page)?\b|^(?:›|»|>)$", marker, re.I):
            return link, absolute
    return None, None


def _enrich_from_detail_page(context, tender: dict, *, cache_document: bool = True,
                             timeout_ms: int = 25_000) -> bool:
    detail = context.new_page()
    try:
        detail.goto(tender["source_url"], wait_until="domcontentloaded", timeout=20_000)
        # NIC/Tapestry first returns a JavaScript shell. Parsing immediately at
        # DOMContentLoaded yields an empty page and silently produces N/A rows.
        # Wait for authoritative detail-table labels instead.
        detail.wait_for_function(r"""() => {
            const text = document.body?.innerText || '';
            return text.includes('Tender Reference Number') &&
                   (text.includes('Organisation Chain') || text.includes('Work Description'));
        }""", timeout=timeout_ms)
        fields = {}
        for row in detail.locator("tr").all():
            if row.locator("tr").count() > 0:
                continue
            cells = row.locator("th, td")
            values = [" ".join(cells.nth(index).inner_text().split()) for index in range(cells.count())]
            if len(values) < 2:
                continue
            label = re.sub(r"[^a-z0-9]+", " ", values[0].lower()).strip()
            value = " ".join(value for value in values[1:] if value).strip()
            if label and value and label not in fields:
                fields[label] = value

        def field(*labels):
            for label in labels:
                normalized = re.sub(r"[^a-z0-9]+", " ", label.lower()).strip()
                if normalized in fields:
                    return fields[normalized]
                match = next((value for key, value in fields.items()
                              if len(normalized) >= 8 and (normalized in key or key in normalized)), None)
                if match:
                    return match
            return None

        work_description = field("Work Description", "Description")
        tender["department"] = field("Organisation Chain", "Organization Chain", "Organisation") or tender.get("department")
        tender["reference_number"] = field("Tender Reference Number", "Tender ID") or tender.get("reference_number")
        tender["location"] = field("Location", "Place of Work") or tender.get("location")
        tender["description"] = work_description or tender.get("description")
        closing = field("Bid Submission End Date", "Closing Date") or tender.get("deadline")
        tender["deadline"] = closing
        value = field("Tender Value in Rs", "Tender Value", "Estimated Cost")
        emd = field("EMD Amount in Rs", "EMD Amount", "Earnest Money Deposit")
        value_or_emd = " | ".join(part for part in (
            f"Tender Value: {value}" if value else None,
            f"EMD: {emd}" if emd else None,
        ) if part) or None
        required_documents = []
        for row in detail.locator("tr").all():
            if row.locator("tr").count() > 0:
                continue
            cells = row.locator("th, td")
            values = [" ".join(cells.nth(index).inner_text().split()) for index in range(cells.count())]
            if not values or not any(re.search(r"\.(?:pdf|xls|xlsx|doc|docx)\b", value, re.I) for value in values):
                continue
            document = " - ".join(value for value in values if value and not value.isdigit())
            if document and document not in required_documents:
                required_documents.append(document)

        eligibility = " | ".join(filter(None, (
            field("NDA Pre Qualification", "NDA/Pre Qualification", "Pre Qualification Details"),
            field("Independent External Monitor Remarks"),
        ))) or None
        important_clauses = " | ".join(filter(None, (
            field("Tender Type"), field("Tender Category"), field("Form Of Contract"),
            field("Withdrawal Allowed"), field("Payment Mode"),
            field("Period Of Work Days"), field("Bid Validity Days"),
            field("Tender Fee in Rs", "Tender Fee"), field("EMD Exemption Allowed"),
        ))) or None
        key_points = tender.setdefault("key_points", {})
        extracted_points = {
            "bid_end_date": closing,
            "bid_opening_date": field("Bid Opening Date") or key_points.get("bid_opening_date"),
            "published_date": field("Published Date") or key_points.get("published_date"),
            "estimated_value_or_emd": value_or_emd,
            "budget": value,
            "item_category": field("Product Category", "Tender Category"),
            "minimum_turnover_required": field(
                "Minimum Average Annual Turnover of the bidder", "Minimum Average Annual Turnover"
            ),
            "experience_required": field(
                "Years of Past Experience Required", "Past Experience", "Experience Criteria"
            ),
            "documents_required": required_documents,
            "key_eligibility_notes": eligibility,
            "important_clauses": important_clauses,
        }
        key_points.update({key: value for key, value in extracted_points.items() if value not in (None, "", [])})
        if not cache_document:
            return bool(fields)

        candidates = []
        for link in detail.locator("a[href]").all():
            href = link.get_attribute("href") or ""
            marker = " ".join((link.inner_text(), link.get_attribute("title") or "", href))
            if re.search(r"\.pdf\b|download.*document|tender.*document|notice.*inviting|\bNIT\b", marker, re.I):
                candidates.append(urljoin(detail.url, href))
        for document_url in candidates[:12]:
            try:
                response = context.request.get(document_url, timeout=20_000)
                content = response.body()
                if response.ok and content[:4] == b"%PDF":
                    token = uuid4().hex
                    _document_cache[token] = (time() + 1800, content)
                    tender["document_token"] = token
                    tender["document_url"] = document_url
                    break
            except Exception:
                continue
        return bool(fields)
    except Exception:
        return False
    finally:
        detail.close()


def _ensure_browser():
    global _playwright, _browser
    if _browser and _browser.is_connected():
        return
    _playwright = sync_playwright().start()
    _browser = _playwright.chromium.launch(headless=True)


def _close(session_id: str):
    session = _sessions.pop(session_id, None)
    if session:
        session["context"].close()
    for token, detail in list(_detail_tokens.items()):
        if detail["session_id"] == session_id:
            _detail_tokens.pop(token, None)


def _cleanup():
    for session_id, session in list(_sessions.items()):
        if time() - session["created_at"] > session.get("ttl", SESSION_TTL_SECONDS):
            _close(session_id)
    for token, (expires_at, _) in list(_document_cache.items()):
        if expires_at <= time():
            _document_cache.pop(token, None)


def get_cached_tender_document(token: str) -> bytes | None:
    _cleanup()
    cached = _document_cache.get(token)
    return cached[1] if cached else None


def _render_live_tender_html(detail_token: str) -> str | None:
    """Render one NIC tender using the retained official portal session."""
    _cleanup()
    detail_session = _detail_tokens.get(detail_token)
    if not detail_session:
        return None
    if detail_session.get("html"):
        return detail_session["html"]
    session = _sessions.get(detail_session["session_id"])
    if not session:
        return None

    detail = session["context"].new_page()
    try:
        detail.goto(
            detail_session["source_url"],
            wait_until="domcontentloaded",
            timeout=20_000,
        )
        detail.wait_for_function(r"""() => {
            const text = document.body?.innerText || '';
            return text.includes('Tender Reference Number') &&
                   (text.includes('Organisation Chain') || text.includes('Work Description'));
        }""", timeout=25_000)
        html = detail.content()
        # Serve a static official-page snapshot. Removing scripts prevents the
        # copied Tapestry application from trying to reuse its session through
        # localhost; the base element keeps official styles and images working.
        html = re.sub(r"<script\b[^>]*>.*?</script\s*>", "", html,
                      flags=re.I | re.S)
        html = re.sub(r"<meta\b[^>]*http-equiv=[\"']?refresh[\"']?[^>]*>", "",
                      html, flags=re.I)
        base = '<base href="https://defproc.gov.in/nicgep/">'
        html = re.sub(r"<head([^>]*)>", rf"<head\1>{base}", html,
                      count=1, flags=re.I)
        detail_session["html"] = html
        return html
    finally:
        detail.close()


async def render_live_tender_html(detail_token: str) -> str | None:
    return await asyncio.get_running_loop().run_in_executor(
        _executor, _render_live_tender_html, detail_token
    )


def _get_live_tender_metadata(detail_token: str) -> dict | None:
    """Load one result card's full official metadata on demand."""
    _cleanup()
    detail_session = _detail_tokens.get(detail_token)
    if not detail_session:
        return None
    if detail_session.get("metadata"):
        return detail_session["metadata"]
    session = _sessions.get(detail_session["session_id"])
    if not session:
        return None
    tender = dict(detail_session["tender"])
    tender["detail_token"] = detail_token
    if not _enrich_from_detail_page(
        session["context"], tender, cache_document=False, timeout_ms=15_000
    ):
        return None
    detail_session["metadata"] = tender
    return tender


async def get_live_tender_metadata(detail_token: str) -> dict | None:
    return await asyncio.get_running_loop().run_in_executor(
        _executor, _get_live_tender_metadata, detail_token
    )


def _enrich_live_tender(tender: dict) -> dict:
    """Fetch one selected NIC tender's detail page without slowing search."""
    _ensure_browser()
    detail_token = tender.get("detail_token")
    detail_session = _detail_tokens.get(detail_token) if detail_token else None
    if detail_session:
        session = _sessions.get(detail_session["session_id"])
        if session:
            tender["source_url"] = detail_session["source_url"]
            if not _enrich_from_detail_page(session["context"], tender):
                raise RuntimeError("The official tender detail table did not load in the retained session")
            return tender
    context = _browser.new_context(user_agent="Mozilla/5.0")
    try:
        if not _enrich_from_detail_page(context, tender):
            raise RuntimeError("The official tender detail table did not load")
        return tender
    finally:
        context.close()


async def enrich_live_tender(tender: dict) -> dict:
    return await asyncio.get_running_loop().run_in_executor(_executor, _enrich_live_tender, tender)


def _create(keyword: str, portal: str | None):
    _ensure_browser()
    _cleanup()
    config = PORTAL_CONFIG.get(portal or DEFAULT_PORTAL)
    if not config:
        raise ValueError("Unsupported procurement portal")
    context = _browser.new_context(user_agent="Mozilla/5.0")
    page = context.new_page()
    try:
        page.goto(config["search_url"], wait_until="domcontentloaded", timeout=30_000)
        page.locator("#workItemTitle").fill(keyword)
        tender_type = page.locator("#TenderType")
        if tender_type.count() > 0:
            # NIC advanced search requires a tender type. Open Tender is the
            # public, actively biddable catalogue expected by Tender Saar.
            tender_type.select_option("1")
        captcha = page.locator("#captchaImage")
        captcha.wait_for(state="visible", timeout=15_000)
        image = "data:image/png;base64," + base64.b64encode(captcha.screenshot(type="png")).decode("ascii")
        session_id = uuid4().hex
        _sessions[session_id] = {"context": context, "page": page, "created_at": time(), "config": config, "keyword": keyword}
        return session_id, image
    except Exception:
        context.close()
        raise


def _verify(session_id: str, captcha: str):
    _cleanup()
    session = _sessions.get(session_id)
    if not session:
        return [], "Your verification session expired. Please request a new CAPTCHA.", None, None
    page, config, keyword = session["page"], session["config"], session["keyword"]
    retain_session = False
    try:
        dialog_messages = []

        def handle_dialog(dialog):
            dialog_messages.append(dialog.message)
            dialog.dismiss()

        page.on("dialog", handle_dialog)
        page.locator("#captchaText").fill(captcha.strip())
        try:
            page.locator("#submit").click(timeout=20_000)
            page.wait_for_function(r"""() => {
                // The NIC portal briefly replaces the whole document while its
                // Tapestry application navigates. During that interval `body`
                // can legitimately be null, so the readiness predicate must be
                // safe to evaluate repeatedly.
                const bodyText = document.body?.innerText || '';
                return Boolean(
                    document.querySelector('#table') ||
                    document.querySelector('.message_box, .alerttext .error') ||
                    /no\s+(active\s+)?tenders?|no\s+(records?|results?)\s+(were\s+)?found/i.test(bodyText)
                );
            }""", timeout=20_000)
        except Exception:
            message = " ".join(dialog_messages)
            if re.search(r"captcha", message, re.I):
                return [], message or "The CAPTCHA did not match. Please request a new one.", keyword, config["source_site"]
            # Never expose Playwright/JavaScript internals in the UI. The
            # session is no longer reusable after a failed navigation, so tell
            # the user exactly how to retry.
            return [], "The official portal did not finish loading its result page. Please request a new CAPTCHA and try again.", keyword, config["source_site"]
        body = page.locator("body").inner_text()
        portal_message = " ".join(dialog_messages)
        if re.search(r"invalid\s+captcha|captcha.*(?:incorrect|mismatch|wrong)", f"{portal_message} {body}", re.I):
            return [], "The CAPTCHA did not match. Please request a new one.", keyword, config["source_site"]
        validation = page.locator(".message_box .error, .alerttext .error")
        if validation.count() > 0:
            message = " ".join(validation.first.inner_text().split())
            return [], f"The official portal rejected the search: {message}", keyword, config["source_site"]
        body = page.locator("body").inner_text()
        _save_debug_result(page)
        tenders = []
        seen_urls = set()
        visited_pages = {page.url}
        for _ in range(500):
            tenders.extend(_extract_result_page(page, config, seen_urls))
            next_link, next_url = _next_results_link(page, visited_pages)
            if next_link is None:
                break
            visited_pages.add(next_url)
            next_link.click(timeout=20_000)
        else:
            return [], "The official portal exposed more than 500 result pages; the search was stopped safely.", keyword, config["source_site"]
        no_results = re.search(r"no\s+(?:active\s+)?tenders?|no\s+(?:records?|results?)\s+(?:were\s+)?found|search.*(?:no|zero)\s+results", body, re.I)
        if not tenders and not no_results:
            return [], f"The official result page could not be parsed. Diagnostic HTML saved to {DEBUG_RESULT_PATH}.", keyword, config["source_site"]
        if tenders:
            # Keep the official search session so an individual detail page can
            # be opened on demand. Do not visit every detail page here: doing so
            # added 10–15 seconds to every new keyword search.
            session["created_at"] = time()
            session["ttl"] = DETAIL_SESSION_TTL_SECONDS
            for tender in tenders:
                token = uuid4().hex
                _detail_tokens[token] = {
                    "session_id": session_id,
                    "source_url": tender["source_url"],
                    "tender": dict(tender),
                }
                tender["detail_token"] = token
            retain_session = True
        return tenders, None, keyword, config["source_site"]
    finally:
        if not retain_session:
            _close(session_id)


async def create_captcha_session(keyword: str, portal: str | None = None):
    return await asyncio.get_running_loop().run_in_executor(_executor, _create, keyword, portal)


async def verify_captcha_and_search(session_id: str, captcha: str):
    return await asyncio.get_running_loop().run_in_executor(_executor, _verify, session_id, captcha)
