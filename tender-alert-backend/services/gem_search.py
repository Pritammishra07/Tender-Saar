import time
from datetime import datetime
from urllib.parse import urljoin

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


GEM_BIDS_URL = "https://bidplus.gem.gov.in/all-bids"
PAGE_SIZE = 10
CACHE_TTL_SECONDS = 15 * 60  # re-scrape at most every 15 minutes per keyword

# In-memory cache: keyword -> {"tenders": list[dict], "fetched_at": float}
_gem_cache: dict[str, dict] = {}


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


def _bid_end_sort_key(tender: dict) -> datetime:
    """Tenders with the most time left to bid sort first; unparseable dates sort last."""
    raw_deadline = tender.get("deadline") or ""
    for fmt in ("%d-%m-%Y %I:%M %p", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M"):
        try:
            return datetime.strptime(raw_deadline.strip(), fmt)
        except ValueError:
            continue
    return datetime.min


def _extract_cards(page) -> list[dict]:
    tenders = []
    for card in page.locator("#bidCard .card").all():
        bid_links = card.locator("a.bid_no_hover")
        if bid_links.count() == 0:
            continue

        bid_link = bid_links.first
        source_url = _attribute(bid_link, "href")
        title_links = card.locator(".card-body .col-md-4 a")
        title_link = title_links.first
        title = _attribute(title_link, "data-content") or _text(title_link) if title_links.count() else None
        department_rows = card.locator(".card-body .col-md-5 .row")

        tenders.append({
            "title": title or "Untitled GeM Tender",
            "department": _text(department_rows.nth(1)) if department_rows.count() > 1 else None,
            "deadline": _text(card.locator(".end_date")),
            "location": None,
            "reference_number": _text(bid_link),
            "description": title,
            "source_url": urljoin(GEM_BIDS_URL, source_url) if source_url else None,
            "document_id": source_url.rstrip("/").split("/")[-1] if source_url else None,
            "source_site": "GeM Portal",
            "portal_url": GEM_BIDS_URL,
            "key_points": None,
            "live": True,
        })
    return tenders  # sorting happens globally after all pages are collected, not per page


def _scrape_all_gem_tenders(keyword: str | None) -> list[dict]:
    """Walk every page of GeM results for this keyword and return the full, globally-sorted list."""
    all_tenders: list[dict] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(user_agent="Mozilla/5.0")
        try:
            page.goto(GEM_BIDS_URL, wait_until="domcontentloaded", timeout=30000)
            page.locator("#searchBid").fill(keyword or "")
            page.locator("button.search_btn").click()
            page.locator("#bidCard .card").first.wait_for(timeout=20000)

            seen_first_bid = None
            while True:
                all_tenders.extend(_extract_cards(page))

                next_page = page.get_by_text("Next", exact=True)
                if not next_page.is_visible():
                    break

                previous_bid = _text(page.locator("a.bid_no_hover").first)
                next_page.click()
                page.wait_for_timeout(750)
                current_bid = _text(page.locator("a.bid_no_hover").first)

                # stop if GeM stopped actually advancing (last page reached / loop guard)
                if current_bid == previous_bid or current_bid == seen_first_bid:
                    break
                seen_first_bid = seen_first_bid or previous_bid
        finally:
            browser.close()

    # de-dupe (GeM's "Next" can occasionally repeat a row at page boundaries)
    deduped = {t["document_id"] or t["reference_number"] or t["title"]: t for t in all_tenders}
    return sorted(deduped.values(), key=_bid_end_sort_key, reverse=True)


def search_gem_tenders(keyword: str | None = None, page_number: int = 1) -> tuple[int, list[dict]]:
    """
    Return one page of GeM tenders, sorted so tenders with the MOST time
    left to bid appear first — sorted globally across all pages, not
    just within a single page.

    `total` returned is the count of tenders we actually scraped and can
    paginate over (not GeM's own on-page counter), so `has_more` in
    main.py stays accurate even if GeM's counter and our scrape drift.
    """
    page_number = max(page_number, 1)
    cache_key = (keyword or "").strip().lower()
    cached = _gem_cache.get(cache_key)

    if not cached or (time.time() - cached["fetched_at"]) > CACHE_TTL_SECONDS:
        sorted_tenders = _scrape_all_gem_tenders(keyword)
        cached = {"tenders": sorted_tenders, "fetched_at": time.time()}
        _gem_cache[cache_key] = cached

    total = len(cached["tenders"])
    start = (page_number - 1) * PAGE_SIZE
    end = start + PAGE_SIZE
    page_slice = cached["tenders"][start:end]
    return total, page_slice