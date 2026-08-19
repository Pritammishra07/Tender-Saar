import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from time import perf_counter, time
from urllib.parse import urljoin

from playwright.sync_api import Browser, Playwright, TimeoutError as PlaywrightTimeoutError, sync_playwright

GEM_BIDS_URL = "https://bidplus.gem.gov.in/all-bids"
PAGE_SIZE = 10
DASHBOARD_CACHE_TTL_SECONDS = 15 * 60

# Sync Playwright must stay on the thread that created it. A single dedicated
# worker provides reusable Chromium while remaining compatible with Uvicorn's
# Windows --reload selector loop (which cannot launch asyncio subprocesses).
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="gem-playwright")
_lock = threading.Lock()
_playwright: Playwright | None = None
_browser: Browser | None = None
_dashboard_cache: dict | None = None


def _ms(start: float) -> int:
    return round((perf_counter() - start) * 1000)


def _ensure_browser() -> int:
    global _playwright, _browser
    started = perf_counter()
    with _lock:
        if _browser and _browser.is_connected():
            return 0
        _playwright = sync_playwright().start()
        _browser = _playwright.chromium.launch(headless=True)
    return _ms(started)


def _stop_browser() -> None:
    global _playwright, _browser
    with _lock:
        if _browser:
            _browser.close()
        if _playwright:
            _playwright.stop()
        _browser = None
        _playwright = None


async def _worker(function, *args):
    return await asyncio.get_running_loop().run_in_executor(_executor, function, *args)


async def start_gem_browser() -> int:
    return await _worker(_ensure_browser)


async def stop_gem_browser() -> None:
    await _worker(_stop_browser)


def _text(locator) -> str | None:
    try:
        value = locator.inner_text(timeout=1000).strip()
        return value or None
    except PlaywrightTimeoutError:
        return None


def _attribute(locator, name: str) -> str | None:
    try:
        return locator.get_attribute(name, timeout=1000)
    except PlaywrightTimeoutError:
        return None


def _deadline_key(tender: dict) -> tuple[int, datetime]:
    raw = tender.get("deadline") or ""
    for fmt in ("%d-%m-%Y %I:%M %p", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M"):
        try:
            value = datetime.strptime(raw.strip(), fmt)
            return (2 if value > datetime.now() else 1, value)
        except ValueError:
            continue
    return (0, datetime.min)


def _first(document: dict, key: str):
    value = document.get(key)
    return value[0] if isinstance(value, list) and value else value


def _first_available(document: dict, *keys: str):
    for key in keys:
        value = _first(document, key)
        if value not in (None, ""):
            return value
    return None


def _display_date(raw) -> str | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).strftime("%d-%m-%Y %I:%M %p")
    except ValueError:
        return str(raw)


def _from_document(document: dict) -> dict:
    document_id = str(document.get("id") or _first(document, "b_id") or "")
    title = _first(document, "bd_category_name") or _first(document, "b_category_name") or "Untitled GeM Tender"
    raw_deadline = _first(document, "final_end_date_sort")
    deadline = _display_date(raw_deadline)
    published_date = _display_date(_first_available(
        document, "bid_start_date", "bid_start_date_sort", "start_date", "created_at", "b_created_date"
    ))
    budget = _first_available(
        document, "estimated_bid_value", "estimated_value", "bid_value", "tender_value", "value"
    )
    emd = _first_available(document, "emd", "emd_amount", "earnest_money_deposit")
    value_or_emd = " | ".join(part for part in (
        f"Tender Value: {budget}" if budget not in (None, "") else None,
        f"EMD: {emd}" if emd not in (None, "") else None,
    ) if part) or None
    return {
        "title": title,
        "department": _first(document, "ba_official_details_deptName"),
        "deadline": deadline, "location": None,
        "reference_number": _first(document, "b_bid_number"), "description": title,
        "source_url": f"https://bidplus.gem.gov.in/showbidDocument/{document_id}" if document_id else None,
        "document_id": document_id or None, "source_site": "GeM Portal", "portal_url": GEM_BIDS_URL,
        "key_points": {
            "bid_end_date": deadline,
            "published_date": published_date,
            "budget": str(budget) if budget not in (None, "") else None,
            "estimated_value_or_emd": value_or_emd,
        },
        "live": True,
    }


def _block_nonessential(route) -> None:
    if route.request.resource_type in {"image", "font", "media"}:
        route.abort()
    else:
        route.continue_()


def _scrape_sync(keyword: str | None, page_number: int = 1) -> tuple[list[dict], int, dict[str, int]]:
    timings = {"browser_start_ms": _ensure_browser()}
    started = perf_counter()
    context = _browser.new_context(user_agent="Mozilla/5.0")  # type: ignore[union-attr]
    timings["context_creation_ms"] = _ms(started)
    context.route("**/*", _block_nonessential)
    started = perf_counter()
    page = context.new_page()
    timings["page_creation_ms"] = _ms(started)
    found = []
    total_available = 0
    try:
        started = perf_counter()
        page.goto(GEM_BIDS_URL, wait_until="domcontentloaded", timeout=20_000)
        timings["navigation_ms"] = _ms(started)
        started = perf_counter()
        page.locator("#searchBid").fill(keyword or "")
        page.evaluate("window.filter.sort='Bid-End-Date-Latest'; window.currentPage=1")
        with page.expect_response(lambda response: response.url.endswith("/all-bids-data") and response.request.method == "POST", timeout=15_000) as response_info:
            page.locator("button.search_btn").click()
        payload = response_info.value.json()["response"]["response"]
        total_available = int(payload.get("numFound") or 0)
        found.extend(_from_document(document) for document in payload.get("docs", []))
        timings["portal_response_ms"] = _ms(started)
        started = perf_counter()
        for _ in range(2, max(page_number, 1) + 1):
            next_page = page.get_by_text("Next", exact=True)
            if not next_page.is_visible():
                break
            with page.expect_response(lambda response: response.url.endswith("/all-bids-data") and response.request.method == "POST", timeout=10_000) as next_response:
                next_page.click()
            next_payload = next_response.value.json()["response"]["response"]
            found.extend(_from_document(document) for document in next_payload.get("docs", []))
        timings["parsing_ms"] = _ms(started)
    finally:
        context.close()
    started = perf_counter()
    unique = {t["document_id"] or t["reference_number"] or t["title"]: t for t in found}
    tenders = sorted(unique.values(), key=_deadline_key, reverse=True)
    timings["normalization_ms"] = _ms(started)
    return tenders, total_available, timings


async def discover_gem_tenders(keyword: str | None = None, page_number: int = 1):
    return await _worker(_scrape_sync, keyword, max(page_number, 1))


async def search_gem_tenders(keyword: str | None = None, page_number: int = 1):
    tenders, total, timings = await discover_gem_tenders(keyword, page_number)
    start = (max(page_number, 1) - 1) * PAGE_SIZE
    return total, tenders[start:start + PAGE_SIZE], timings


async def get_gem_dashboard_snapshot():
    global _dashboard_cache
    if _dashboard_cache and time() - _dashboard_cache["fetched_at"] < DASHBOARD_CACHE_TTL_SECONDS:
        tenders = _dashboard_cache["tenders"]
        return _dashboard_cache["total"], tenders[:4], "dashboard_cache", {"total_ms": 0}
    tenders, total, timings = await discover_gem_tenders(None)
    _dashboard_cache = {"tenders": tenders, "total": total, "fetched_at": time()}
    return total, tenders[:4], "live", timings
