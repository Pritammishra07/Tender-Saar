import os, json, re
from google import genai
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

SUMMARY_PROMPT = """You are analyzing a government tender/bid document (GeM Bid Document) to help a potential bidder quickly understand what matters before deciding to participate.

Extract ONLY the key points a bidder MUST know. Return ONLY a JSON object, nothing else — no preamble, no markdown fences.

Structure:
{{
  "title": "...",
  "bid_number": "...",
  "bid_end_date": "...",
  "bid_opening_date": "...",
  "ministry_name": "...",
  "department_name": "...",
  "item_category": "...",
  "budget": "...",
  "total_quantity": "...",
  "estimated_value_or_emd": "...",
  "minimum_turnover_required": "...",
  "experience_required": "...",
  "mse_startup_relaxation": "...",
  "documents_required": ["...", "..."],
  "delivery_timeline": "...",
  "key_eligibility_notes": "...",
  "important_clauses": "..."
}}

Use null for any field not found in the document. Keep each value short (max 2 sentences).

For GeM documents, take Bid Number from the upper-right "Bid Number" field; do not use the document ID.
Copy Ministry/State Name, Department Name, and Item Category exactly as shown in the Bid Details table.
If an explicit tender value or budget is stated, return it as budget. Do not estimate a budget.

Bid document text:
\"\"\"
{doc_text}
\"\"\""""


def _gem_field(doc_text: str, label: str, next_labels: tuple[str, ...]) -> str | None:
    """Read a labelled value directly from a GeM document's extracted text."""
    next_pattern = "|".join(re.escape(item) for item in next_labels)
    match = re.search(
        rf"{re.escape(label)}\s*:?[\s]*(.*?)(?=\s*(?:{next_pattern})\b|$)",
        doc_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    value = " ".join(match.group(1).split()).strip(" :/") if match else ""
    # A missing subsequent label must not turn the rest of the bid document
    # into one identity field and break the summary PDF layout.
    return value[:600].rsplit(" ", 1)[0] if len(value) > 600 else value


def extract_gem_identity_fields(doc_text: str) -> dict:
    """Return authoritative fields that should never depend on model inference."""
    normalized = " ".join(doc_text.split())
    bid_match = re.search(r"Bid\s+Number\s*:\s*(GEM/[^\s]+)", normalized, re.IGNORECASE)
    return {
        "bid_number": bid_match.group(1) if bid_match else "",
        "ministry_name": _gem_field(normalized, "Ministry/State Name", ("Department Name", "Organisation Name")),
        "department_name": _gem_field(normalized, "Department Name", ("Organisation Name", "Office Name")),
        "item_category": _gem_field(normalized, "Item Category", ("GeMARPTS", "Searched Strings", "Years of Past Experience")),
    }

def summarize_bid(doc_text: str) -> dict:
    prompt = SUMMARY_PROMPT.format(doc_text=doc_text)
    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt
    )
    raw = response.text.strip()
    if raw.startswith("```"):
        raw = raw.strip("`").replace("json", "", 1).strip()
    try:
        summary = json.loads(raw)
    except json.JSONDecodeError:
        print("Failed to parse summary:", raw)
        summary = {}

    # The bid document itself is the source of truth for identity fields.  This
    # also protects generated summaries when a model omits or paraphrases one.
    for key, value in extract_gem_identity_fields(doc_text).items():
        if value:
            summary[key] = value
    return summary
