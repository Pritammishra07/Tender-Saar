from contextlib import asynccontextmanager
import asyncio
from datetime import datetime, timedelta
import json
import logging
import re
from pathlib import Path
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from services.fetcher import fetch_clean_text
from services.extractor import extract_tenders
from services.matcher import match_tenders
from services.db import supabase
from models.schemas import (ScrapeRequest, MatchRequest, EProcCaptchaRequest, EProcCaptchaVerifyRequest, LiveTenderSummaryRequest,
                            IrepsOtpRequest, IrepsOtpVerifyRequest, IrepsOtpSendRequest)
from fastapi.responses import HTMLResponse, StreamingResponse
from io import BytesIO
from time import monotonic
from urllib.parse import urlparse
from services.pdf_generator import generate_tenders_pdf, generate_tender_summary_pdf
from services.pdf_extractor import extract_pdf_text, extract_pdf_bytes
from services.bid_summarizer import summarize_bid, extract_gem_identity_fields
from services.gem_search import PAGE_SIZE, discover_gem_tenders, get_gem_dashboard_snapshot, start_gem_browser, stop_gem_browser
from services.eproc_async_search import (create_captcha_session, verify_captcha_and_search,
                                         get_cached_tender_document, enrich_live_tender,
                                         get_live_tender_metadata,
                                         render_live_tender_html)
from services.ireps_search import (refresh_ireps_captcha, request_ireps_otp,
                                   send_ireps_otp, verify_ireps_otp)

logging.basicConfig(level=logging.INFO)
search_logger = logging.getLogger("tender_saar.search")
MAX_BID_WINDOW_DAYS = 45


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Warm browser infrastructure, but do not make a portal request at startup.
    try:
        await start_gem_browser()
    except Exception as error:
        search_logger.warning("GeM browser warmup failed: %s", error)
    yield
    await stop_gem_browser()


app = FastAPI(title="Tender Alert API", lifespan=lifespan)

PORTAL_URLS = {
    "GeM Portal": "https://bidplus.gem.gov.in/all-bids",
    "eProcurement Govt of India": "https://eprocure.gov.in/eprocure/app",
    "CPPP ePublishing": "https://eprocure.gov.in/epublish/app",
    "Indian Railways IREPS": "https://www.ireps.gov.in/epsn/jsp/index.jsp",
    "CPWD eTendering": "https://etenders.gov.in/eprocure/app",
    "Defence eProcurement": "https://defproc.gov.in/",
}

GEM_SUMMARY_CACHE_TTL_SECONDS = 15 * 60
gem_summary_pdf_cache: dict[str, tuple[float, bytes]] = {}
GEM_SUMMARY_DISK_CACHE = Path(__file__).resolve().parent / "cache" / "gem_summaries"
TENDER_SUMMARY_DISK_CACHE = Path(__file__).resolve().parent / "cache" / "tender_summaries"


def is_supported_summary_document_url(source_url: str | None) -> bool:
    """Avoid fetching portal listing pages when a tender has no document URL."""
    if not source_url:
        return False
    path = urlparse(source_url).path.lower()
    return path.endswith(".pdf") or "showbiddocument" in path

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server ka URL
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health():
    return {"status": "running"}

@app.get("/tenders/pdf")
def download_tenders_pdf():
    all_tenders = supabase.table("tenders").select("*").execute().data
    pdf_buffer = generate_tenders_pdf(all_tenders)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=tenders_report.pdf"}
    )

@app.get("/tenders/summarize")
def summarize_tender(pdf_url: str, title: str | None = None):
    try:
        doc_text = extract_pdf_text(pdf_url)
        summary = summarize_bid(doc_text)
        return {"title": title or summary.get("title"), "pdf_url": pdf_url, "summary": summary}
    except ValueError as e:
        return {"title": title, "pdf_url": pdf_url, "error": str(e)}


@app.get("/tenders/portals")
def list_portals():
    rows = supabase.table("tenders").select("source_site").execute().data
    portals = sorted({row.get("source_site") for row in rows if row.get("source_site")})
    return {"portals": portals}


@app.post("/eprocurement/captcha")
async def create_eprocurement_captcha(request: EProcCaptchaRequest):
    session_id, captcha_image = await create_captcha_session(request.keyword, request.portal)
    return {"session_id": session_id, "captcha_image": captcha_image, "expires_in": 300}


@app.post("/eprocurement/verify")
async def verify_eprocurement_captcha(request: EProcCaptchaVerifyRequest):
    tenders, error, keyword, source_site = await verify_captcha_and_search(request.session_id, request.captcha)
    if error:
        raise HTTPException(status_code=400, detail=error)
    database_results = await asyncio.to_thread(_database_search, keyword, None, source_site)
    merged, metrics = _merge_active_results(tenders, database_results, keyword, None)
    # These rows came directly from the official portal's active-tender search after
    # a successful CAPTCHA. Do not discard them merely because a portal-specific
    # deadline string could not be normalized locally.
    merged_aliases = {alias for tender in merged for alias in _identity_aliases(tender)}
    preserved = 0
    for tender in tenders:
        aliases = _identity_aliases(tender)
        if any(alias in merged_aliases for alias in aliases):
            continue
        if not _is_open_active(tender):
            continue
        merged.append({**tender, "result_source": "live"})
        merged_aliases.update(aliases)
        preserved += 1
    merged.sort(key=lambda tender: _deadline(tender) or datetime.min, reverse=True)
    metrics["official_rows_preserved"] = preserved
    metrics["final_active_results"] = len(merged)
    search_logger.info("eProcurement verify portal=%s live=%s database=%s final=%s metrics=%s",
                       source_site, len(tenders), len(database_results), len(merged), metrics)
    return {"count": len(merged), "live": True, "source": "live_and_database" if database_results else "live",
            "metrics": {**metrics, "live_results_found": len(tenders), "database_results_found": len(database_results)},
            "tenders": merged}


@app.get("/eprocurement/tender/{detail_token}", response_class=HTMLResponse)
async def view_eprocurement_tender(detail_token: str):
    html = await render_live_tender_html(detail_token)
    if html is None:
        raise HTTPException(
            status_code=410,
            detail="This official tender session expired. Run the Defence search again.",
        )
    return HTMLResponse(content=html)


@app.get("/eprocurement/tender/{detail_token}/metadata")
async def eprocurement_tender_metadata(detail_token: str):
    tender = await get_live_tender_metadata(detail_token)
    if tender is None:
        raise HTTPException(
            status_code=410,
            detail="This official tender session expired. Run the portal search again.",
        )
    # Never expose the portal's temporary, session-bound DirectLink as a public
    # browser destination. The frontend uses detail_token for View Tender.
    return {key: value for key, value in tender.items() if key != "source_url"}


@app.post("/ireps/otp/request")
async def create_ireps_otp(request: IrepsOtpRequest):
    try:
        session_id, captcha_image = await request_ireps_otp(request.keyword, request.mobile)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        search_logger.exception("IREPS OTP request failed")
        raise HTTPException(status_code=503, detail=f"IREPS OTP service is unavailable: {error}") from error
    return {"session_id": session_id, "captcha_image": captcha_image, "expires_in": 300, "status": "captcha_required"}


@app.post("/ireps/otp/send")
async def send_ireps_otp_code(request: IrepsOtpSendRequest):
    error = await send_ireps_otp(request.session_id, request.captcha)
    if error:
        if re.search(r"maximum\s+otp\s+limit|otp\s+limit\s+exceeded", error, re.I):
            # The failed Get OTP AJAX request consumes the CAPTCHA. Keep the
            # browser session but provide a fresh CAPTCHA so today's retained
            # OTP can be submitted directly without requesting another OTP.
            captcha_image, refresh_error = await refresh_ireps_captcha(request.session_id)
            if refresh_error:
                raise HTTPException(status_code=400, detail=refresh_error)
            return {"status": "existing_daily_otp_required", "message": error,
                    "captcha_image": captcha_image}
        raise HTTPException(status_code=400, detail=error)
    return {"status": "otp_sent"}


@app.post("/ireps/otp/verify")
async def complete_ireps_otp(request: IrepsOtpVerifyRequest):
    try:
        live_results, error, keyword = await verify_ireps_otp(
            request.session_id, request.otp, request.captcha
        )
    except Exception as exception:
        search_logger.exception("IREPS OTP verification failed")
        raise HTTPException(
            status_code=502,
            detail=f"IREPS verification could not complete: {exception}",
        ) from exception
    if error:
        raise HTTPException(status_code=400, detail=error)
    database_results = await asyncio.to_thread(_database_search, keyword, None, "Indian Railways IREPS")
    merged, metrics = _merge_active_results(live_results, database_results, keyword, None)
    return {"count": len(merged), "live": True, "source": "live_and_database" if database_results else "live",
            "metrics": {**metrics, "live_results_found": len(live_results), "database_results_found": len(database_results)},
            "tenders": merged}


def _database_search(keyword: str | None, department: str | None, source_site: str | None) -> list[dict]:
    query = supabase.table("tenders").select("*")
    if keyword:
        keywords = [k.strip() for k in keyword.split(",") if k.strip()]
        conditions = ([f"title.ilike.%{k}%" for k in keywords]
                      + [f"description.ilike.%{k}%" for k in keywords]
                      + [f"department.ilike.%{k}%" for k in keywords])
        query = query.or_(",".join(conditions))
    if department:
        query = query.ilike("department", f"%{department}%")
    if source_site:
        query = query.eq("source_site", source_site)
    return [{**row, "portal_url": PORTAL_URLS.get(row.get("source_site"))} for row in query.execute().data]


def _deadline(tender: dict) -> datetime | None:
    key_points = tender.get("key_points") if isinstance(tender.get("key_points"), dict) else {}
    raw = tender.get("deadline") or key_points.get("bid_end_date")
    if not raw:
        return None
    value = str(raw).strip()
    for fmt in ("%d-%m-%Y %I:%M %p", "%d-%m-%Y %I:%M:%S %p", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M",
                "%d-%b-%Y %I:%M %p", "%d-%b-%Y %I:%M:%S %p", "%d-%b-%Y %H:%M", "%d/%m/%Y %I:%M %p",
                "%d/%m/%Y %I:%M:%S %p", "%d/%m/%Y %H:%M", "%d-%m-%Y", "%d-%b-%Y", "%d/%m/%Y",
                "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(value, fmt)
            return parsed.replace(tzinfo=None)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _search_terms(keyword: str | None) -> list[str]:
    return [" ".join(term.lower().split()) for term in (keyword or "").split(",") if term.strip()]


def _keyword_relevant(tender: dict, keyword: str | None) -> bool:
    terms = _search_terms(keyword)
    if not terms:
        return True
    key_points = tender.get("key_points") if isinstance(tender.get("key_points"), dict) else {}
    searchable = " ".join(str(value or "") for value in (
        tender.get("title"), tender.get("description"), tender.get("department"), tender.get("category"),
        key_points.get("item_category"), tender.get("reference_number")))
    normalized = " ".join(searchable.lower().split())
    return any((re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", normalized) is not None)
               if len(term) <= 3 else term in normalized for term in terms)


def _is_open_active(tender: dict) -> bool:
    status_text = " ".join(str(tender.get(field) or "") for field in ("status", "tender_status", "bid_status")).lower()
    if re.search(r"\b(expired|closed|cancelled|canceled|withdrawn|awarded)\b", status_text):
        return False
    deadline = _deadline(tender)
    now = datetime.now()
    return deadline is not None and now < deadline <= now + timedelta(days=MAX_BID_WINDOW_DAYS)


def _identity_aliases(tender: dict) -> list[str]:
    portal = re.sub(r"\W+", "", str(tender.get("source_site") or "").lower())
    aliases = []
    reference = re.sub(r"\W+", "", str(tender.get("reference_number") or "").lower())
    if reference:
        aliases.append(f"{portal}:reference:{reference}")
    document_id = tender.get("document_id")
    source_url = str(tender.get("source_url") or "").rstrip("/").lower()
    if not document_id and source_url:
        match = re.search(r"/showbiddocument/(\d+)$", source_url)
        document_id = match.group(1) if match else None
    if document_id:
        aliases.append(f"{portal}:document:{document_id}")
    if source_url:
        aliases.append(f"{portal}:url:{source_url}")
    if not aliases:
        aliases.append(f"{portal}:title:{re.sub(r'\W+', '', str(tender.get('title') or '').lower())}")
    return aliases


def _merge_active_results(live_results: list[dict], database_results: list[dict], keyword: str | None,
                          department: str | None) -> tuple[list[dict], dict[str, int]]:
    combined: dict[str, dict] = {}
    alias_index: dict[str, str] = {}
    for stored in database_results:
        aliases = _identity_aliases(stored)
        key = next((alias_index[alias] for alias in aliases if alias in alias_index), aliases[0])
        combined[key] = {**stored, "result_source": "database"}
        for alias in aliases:
            alias_index[alias] = key
    duplicate_count = 0
    for live in live_results:
        aliases = _identity_aliases(live)
        key = next((alias_index[alias] for alias in aliases if alias in alias_index), aliases[0])
        stored = combined.get(key)
        if stored:
            duplicate_count += 1
            # Live values refresh mutable portal fields; DB-only caches/IDs survive.
            merged = dict(stored)
            live_values = {name: value for name, value in live.items() if value is not None and name != "key_points"}
            merged.update(live_values)
            stored_points = stored.get("key_points") if isinstance(stored.get("key_points"), dict) else {}
            live_points = live.get("key_points") if isinstance(live.get("key_points"), dict) else {}
            combined_points = dict(stored_points)
            combined_points.update({name: value for name, value in live_points.items() if value not in (None, "")})
            merged["key_points"] = combined_points or None
            merged["result_source"] = "live_and_database"
            combined[key] = merged
        else:
            combined[key] = {**live, "result_source": "live"}
        for alias in aliases:
            alias_index[alias] = key

    expired_removed = relevance_removed = 0
    active = []
    department_term = (department or "").strip().lower()
    for tender in combined.values():
        if not _is_open_active(tender):
            expired_removed += 1
            continue
        if not _keyword_relevant(tender, keyword) or (department_term and department_term not in str(tender.get("department") or "").lower()):
            relevance_removed += 1
            continue
        active.append(tender)
    active.sort(key=lambda tender: _deadline(tender) or datetime.min, reverse=True)
    return active, {"duplicates_removed": duplicate_count, "expired_removed": expired_removed,
                    "relevance_removed": relevance_removed, "final_active_results": len(active)}


async def _timed_database_search(keyword: str | None, department: str | None, source_site: str | None):
    started = monotonic()
    rows = await asyncio.to_thread(_database_search, keyword, department, source_site)
    return rows, round((monotonic() - started) * 1000)


def _reconcile_live_tenders(tenders: list[dict], search_id: str) -> None:
    """Best-effort batch persistence after the response; summary fields are deliberately untouched."""
    started = monotonic()
    columns = ("title", "department", "deadline", "location", "reference_number", "description", "source_url", "source_site")
    rows = [{key: tender.get(key) for key in columns} for tender in tenders if tender.get("source_url")]
    if not rows:
        return
    try:
        # The deployed table does not currently have a source_url UNIQUE constraint,
        # so an ON CONFLICT upsert is invalid. Reconcile against stable aliases and
        # update by primary key; insert only genuinely new discoveries.
        existing = supabase.table("tenders").select("id,source_url,reference_number").eq("source_site", "GeM Portal").execute().data
        by_url = {str(row.get("source_url") or "").rstrip("/").lower(): row for row in existing if row.get("source_url")}
        by_reference = {re.sub(r"\W+", "", str(row.get("reference_number") or "").lower()): row
                        for row in existing if row.get("reference_number")}
        inserts = []
        for row in rows:
            url_key = str(row.get("source_url") or "").rstrip("/").lower()
            reference_key = re.sub(r"\W+", "", str(row.get("reference_number") or "").lower())
            match = by_url.get(url_key) or by_reference.get(reference_key)
            if match:
                supabase.table("tenders").update(row).eq("id", match["id"]).execute()
            else:
                inserts.append(row)
        for offset in range(0, len(inserts), 100):
            supabase.table("tenders").insert(inserts[offset:offset + 100]).execute()
        search_logger.info(json.dumps({"search_id": search_id, "portal": "GeM Portal", "database_ms": round((monotonic() - started) * 1000),
                                       "result_count": len(rows), "inserted_count": len(inserts), "event": "live_reconcile"}))
    except Exception as error:
        # A storage outage must never turn a successful live portal response into an API failure.
        search_logger.warning("Live tender reconciliation failed search_id=%s: %s", search_id, error)


@app.get("/tenders/dashboard")
async def tender_dashboard():
    total, tenders, source, timings = await get_gem_dashboard_snapshot()
    return {"count": len(tenders), "total_available": total, "source": source, "live": source == "live", "tenders": tenders, "timings": timings}


@app.get("/tenders/search")
async def search_tenders(background_tasks: BackgroundTasks, keyword: str = None, department: str = None, source_site: str = None, page: int = 1):
    if source_site in (None, "GeM Portal"):
        search_id = uuid4().hex
        request_started = monotonic()
        live_outcome, database_outcome = await asyncio.gather(
            discover_gem_tenders(keyword, page),
            _timed_database_search(keyword, department, source_site),
            return_exceptions=True,
        )
        if isinstance(live_outcome, Exception) and isinstance(database_outcome, Exception):
            search_logger.exception("GeM live search and database search both failed", extra={"search_id": search_id})
            raise HTTPException(status_code=503, detail="GeM and stored tender search are temporarily unavailable")

        live_error = live_outcome if isinstance(live_outcome, Exception) else None
        database_error = database_outcome if isinstance(database_outcome, Exception) else None
        live_results, live_total, timings = ([], 0, {}) if live_error else live_outcome
        database_results, database_ms = ([], 0) if database_error else database_outcome
        final_results, metrics = _merge_active_results(live_results, database_results, keyword, department)
        total = max(live_total, len(final_results))
        page = max(page, 1)
        start = (page - 1) * PAGE_SIZE
        tenders = final_results[start:start + PAGE_SIZE]
        source = "database_fallback" if live_error else ("live_and_database" if database_results else "live")
        timings.update({"database_ms": database_ms, "total_ms": round((monotonic() - request_started) * 1000)})
        if live_results:
            background_tasks.add_task(_reconcile_live_tenders, live_results, search_id)
        event = {"search_id": search_id, "portal": source_site, "keyword": keyword, **timings, **metrics,
                 "live_result_count": len(live_results), "database_result_count": len(database_results),
                 "result_count": len(tenders), "source": source,
                 "live_error": str(live_error) if live_error else None, "database_error": str(database_error) if database_error else None}
        search_logger.info(json.dumps(event, default=str))
        portal_statuses = None
        if source_site is None:
            portal_statuses = {
                "GeM Portal": "portal_unavailable" if live_error else "success",
                "eProcurement Govt of India": "captcha_required",
                "CPPP ePublishing": "captcha_required",
                "Indian Railways IREPS": "portal_unavailable",
                "CPWD eTendering": "captcha_required",
                "Defence eProcurement": "captcha_required",
            }
        return {"count": len(tenders), "total_available": total, "page": page, "page_size": PAGE_SIZE,
                "has_more": page * PAGE_SIZE < total, "live": live_error is None, "source": source,
                "live_refresh_failed": live_error is not None, "status": "portal_unavailable" if live_error else "success",
                "portal_error": str(live_error) if live_error else None,
                "search_id": search_id, "timings": timings, "metrics": {**metrics, "live_results_found": len(live_results),
                "database_results_found": len(database_results)}, "portal_statuses": portal_statuses, "tenders": tenders}

    tenders = _database_search(keyword, department, source_site)
    return {"count": len(tenders), "live": False, "source": "database", "tenders": tenders}


@app.get("/tenders/{tender_id}/summary.pdf")
def download_tender_summary(tender_id: str):
    if not re.fullmatch(r"[A-Za-z0-9-]+", tender_id):
        raise HTTPException(status_code=400, detail="Invalid tender ID")
    cached_file = TENDER_SUMMARY_DISK_CACHE / f"{tender_id}.pdf"
    if cached_file.exists():
        return StreamingResponse(
            BytesIO(cached_file.read_bytes()), media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="tender-summary-{tender_id}.pdf"'},
        )
    result = supabase.table("tenders").select("*").eq("id", tender_id).execute()
    if not result.data:
        return {"error": "Tender not found"}

    tender = result.data[0]
    if not tender.get("key_points") and is_supported_summary_document_url(tender.get("source_url")):
        try:
            doc_text = extract_pdf_text(tender["source_url"])
            tender["key_points"] = summarize_bid(doc_text)
            tender["summarized"] = True
            supabase.table("tenders").update({
                "key_points": tender["key_points"],
                "summarized": True,
            }).eq("id", tender_id).execute()
        except Exception as error:
            print(f"Summary generation failed for {tender_id}: {error}")

    pdf_buffer = generate_tender_summary_pdf(tender)
    TENDER_SUMMARY_DISK_CACHE.mkdir(parents=True, exist_ok=True)
    cached_file.write_bytes(pdf_buffer.getvalue())
    filename = f"tender-summary-{tender_id}.pdf"
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/tenders/live/summary.pdf")
async def download_live_tender_summary(request: LiveTenderSummaryRequest):
    """Generate the same branded PDF for session-only official portal rows."""
    tender = request.model_dump()
    tender["key_points"] = {**(request.key_points or {}), "bid_end_date": request.deadline}
    if request.source_url and request.source_site in {
        "eProcurement Govt of India", "CPPP ePublishing", "CPWD eTendering", "Defence eProcurement"
    }:
        try:
            tender = await enrich_live_tender(tender)
        except Exception as error:
            search_logger.warning("Official tender detail extraction failed url=%s: %s", request.source_url, error)
            # A summary download must remain available. The listing metadata is
            # still valid even when the official portal session has expired.
    document_token = tender.get("document_token") or request.document_token
    if document_token:
        document = get_cached_tender_document(document_token)
        if document:
            try:
                document_summary = summarize_bid(extract_pdf_bytes(document))
                tender["key_points"].update({key: value for key, value in document_summary.items() if value})
            except Exception as error:
                search_logger.warning("Official tender PDF summary failed token=%s: %s", document_token, error)
    pdf_buffer = generate_tender_summary_pdf(tender)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="tender-summary.pdf"'},
    )


@app.get("/tenders/gem/{document_id}/summary.pdf")
def download_gem_tender_summary(document_id: str, title: str):
    if not document_id.isdigit():
        raise HTTPException(status_code=400, detail="Invalid GeM document ID")

    cached_file = GEM_SUMMARY_DISK_CACHE / f"{document_id}.pdf"
    if cached_file.exists():
        return StreamingResponse(
            BytesIO(cached_file.read_bytes()), media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="tender-summary.pdf"'},
        )

    cached_summary = gem_summary_pdf_cache.get(document_id)
    if cached_summary and cached_summary[0] > monotonic():
        return StreamingResponse(
            BytesIO(cached_summary[1]),
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="tender-summary.pdf"'},
        )
    if cached_summary:
        gem_summary_pdf_cache.pop(document_id, None)

    pdf_url = f"https://bidplus.gem.gov.in/showbidDocument/{document_id}"
    document_text = ""
    try:
        document_text = extract_pdf_text(pdf_url)
        summary = summarize_bid(document_text)
    except Exception as error:
        search_logger.warning("GeM AI summary unavailable document_id=%s: %s", document_id, error)
        summary = extract_gem_identity_fields(document_text) if document_text else {}

    pdf_buffer = generate_tender_summary_pdf({
        "title": title,
        "source_site": "GeM Portal",
        "source_url": pdf_url,
        "reference_number": summary.get("bid_number"),
        "department": summary.get("department_name"),
        "description": summary.get("item_category"),
        "key_points": summary,
    })
    GEM_SUMMARY_DISK_CACHE.mkdir(parents=True, exist_ok=True)
    cached_file.write_bytes(pdf_buffer.getvalue())
    gem_summary_pdf_cache[document_id] = (monotonic() + GEM_SUMMARY_CACHE_TTL_SECONDS, pdf_buffer.getvalue())
    return StreamingResponse(
        BytesIO(gem_summary_pdf_cache[document_id][1]),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="tender-summary.pdf"'},
    )

@app.post("/scrape")
def scrape(req: ScrapeRequest):
    text = fetch_clean_text(req.url)
    tenders = extract_tenders(text)

    rows = []
    for t in tenders:
        tender_link = t.pop("link", None) or req.url  # fallback to listing page if not found
        row = {**t, "source_url": tender_link, "source_site": req.source_site}

        # agar link ek individual tender/PDF hai, uska summary bhi generate kar do
        try:
            if tender_link and tender_link != req.url:
                pdf_text = extract_pdf_text(tender_link)
                summary = summarize_bid(pdf_text)
                row["key_points"] = summary
                row["summarized"] = True
        except Exception as e:
            print(f"Summary failed for {tender_link}: {e}")
            row["summarized"] = False

        rows.append(row)

    if rows:
        supabase.table("tenders").insert(rows).execute()

    return {"inserted": len(rows), "tenders": rows}

@app.post("/match")
def match(req: MatchRequest):
    all_tenders = supabase.table("tenders").select("*").execute().data
    matched = match_tenders(all_tenders, req.keywords, req.location)
    return {"matched_count": len(matched), "matches": matched}

@app.post("/tenders/backfill-summaries?force=true")
def backfill_summaries(force: bool = False):
    if force:
        tenders = supabase.table("tenders").select("*").execute().data
    else:
        tenders = supabase.table("tenders").select("*").is_("key_points", "null").execute().data

    updated_count = 0
    skipped_count = 0
    for t in tenders:
        source_url = t.get("source_url")
        if not source_url:
            skipped_count += 1
            continue
        try:
            pdf_text = extract_pdf_text(source_url)
            summary = summarize_bid(pdf_text)
            supabase.table("tenders").update({
                "key_points": summary,
                "summarized": True
            }).eq("id", t["id"]).execute()
            updated_count += 1
        except Exception as e:
            print(f"Skipped {source_url}: {e}")
            skipped_count += 1
            continue

    return {"updated": updated_count, "skipped": skipped_count, "total_checked": len(tenders)}
