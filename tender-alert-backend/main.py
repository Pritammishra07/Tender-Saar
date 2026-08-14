from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from services.fetcher import fetch_clean_text
from services.extractor import extract_tenders
from services.matcher import match_tenders
from services.db import supabase
from models.schemas import ScrapeRequest, MatchRequest, EProcCaptchaRequest, EProcCaptchaVerifyRequest
from fastapi.responses import StreamingResponse
from io import BytesIO
from time import monotonic
from urllib.parse import urlparse
from services.pdf_generator import generate_tenders_pdf, generate_tender_summary_pdf
from services.pdf_extractor import extract_pdf_text
from services.bid_summarizer import summarize_bid
from services.gem_search import search_gem_tenders
from services.eproc_async_search import create_captcha_session, verify_captcha_and_search

app = FastAPI(title="Tender Alert API")

PORTAL_URLS = {
    "GeM Portal": "https://bidplus.gem.gov.in/all-bids",
    "eProcurement Govt of India": "https://eprocure.gov.in/eprocure/app",
}

GEM_SUMMARY_CACHE_TTL_SECONDS = 15 * 60
gem_summary_pdf_cache: dict[str, tuple[float, bytes]] = {}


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
    tenders, error = await verify_captcha_and_search(request.session_id, request.captcha)
    if error:
        raise HTTPException(status_code=400, detail=error)
    return {"count": len(tenders), "live": True, "tenders": tenders}


@app.get("/tenders/search")
def search_tenders(keyword: str = None, department: str = None, source_site: str = None, page: int = 1):
    if source_site == "GeM Portal":
        total, tenders = search_gem_tenders(keyword, page_number=page)
        if department:
            department_query = department.lower()
            tenders = [tender for tender in tenders if department_query in (tender.get("department") or "").lower()]
        return {
            "count": len(tenders),
            "total_available": total,
            "page": max(page, 1),
            "page_size": 10,
            "has_more": page * 10 < total,
            "live": True,
            "tenders": tenders,
        }

    query = supabase.table("tenders").select("*")

    if keyword:
        # comma se split karo, extra spaces hatao
        keywords = [k.strip() for k in keyword.split(",") if k.strip()]
        # har keyword ke liye OR condition banao (title YA description mein match ho)
        conditions = [f"title.ilike.%{k}%" for k in keywords] + [f"description.ilike.%{k}%" for k in keywords]
        query = query.or_(",".join(conditions))

    if department:
        query = query.ilike("department", f"%{department}%")

    if source_site:
        query = query.eq("source_site", source_site)

    result = query.execute()
    tenders = [
        {**tender, "portal_url": PORTAL_URLS.get(tender.get("source_site"))}
        for tender in result.data
    ]
    return {"count": len(tenders), "tenders": tenders}


@app.get("/tenders/{tender_id}/summary.pdf")
def download_tender_summary(tender_id: str):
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
    filename = f"tender-summary-{tender_id}.pdf"
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/tenders/gem/{document_id}/summary.pdf")
def download_gem_tender_summary(document_id: str, title: str):
    if not document_id.isdigit():
        raise HTTPException(status_code=400, detail="Invalid GeM document ID")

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
    try:
        summary = summarize_bid(extract_pdf_text(pdf_url))
    except Exception as error:
        print(f"GeM summary generation failed for {document_id}: {error}")
        summary = {}

    pdf_buffer = generate_tender_summary_pdf({
        "title": title,
        "source_site": "GeM Portal",
        "source_url": pdf_url,
        "reference_number": summary.get("bid_number"),
        "department": summary.get("department_name"),
        "description": summary.get("item_category"),
        "key_points": summary,
    })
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
