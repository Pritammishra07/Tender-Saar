import httpx
from pypdf import PdfReader
from io import BytesIO

def extract_pdf_text(pdf_url: str, max_chars: int = 20000) -> str:
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = httpx.get(pdf_url, headers=headers, timeout=30, follow_redirects=True)

    content_type = resp.headers.get("content-type", "")
    if "pdf" not in content_type.lower() and not resp.content[:4] == b"%PDF":
        raise ValueError(f"URL does not point to a PDF (content-type: {content_type})")

    return extract_pdf_bytes(resp.content, max_chars)

def extract_pdf_bytes(content: bytes, max_chars: int = 20000) -> str:
    if not content[:4] == b"%PDF":
        raise ValueError("Downloaded document is not a PDF")
    pdf_file = BytesIO(content)
    reader = PdfReader(pdf_file)

    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""

    text = " ".join(text.split())
    return text[:max_chars]
