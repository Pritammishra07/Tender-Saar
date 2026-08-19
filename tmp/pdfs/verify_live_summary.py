from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parents[2] / "tender-alert-backend"
sys.path.insert(0, str(BACKEND))

from playwright.sync_api import sync_playwright
from services.eproc_async_search import PORTAL_CONFIG, _extract_result_page
from services.pdf_generator import generate_tender_summary_pdf

html = (BACKEND / "debug" / "last_eproc_result.html").read_text(encoding="utf-8")
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True)
    page = browser.new_page()
    page.set_content(html)
    rows = _extract_result_page(page, PORTAL_CONFIG["CPPP ePublishing"], set())
    browser.close()

assert rows, "No rows parsed from saved CPPP result"
expected = rows[0]
assert expected["title"] == "Development Works for new Medical Administrative (Hospital) Building at Munsar Mine"
assert expected["reference_number"] == "MOIL/MOIL LIMITED/CMC/26-27/ET/57 | 2026_MOIL_847961_1"
assert expected["deadline"] == "15-Sep-2026 03:00 PM"
assert expected["department"] == "MOIL Limited"

output = Path(__file__).with_name("corrected-live-summary.pdf")
output.write_bytes(generate_tender_summary_pdf(expected).getvalue())
print(output)
