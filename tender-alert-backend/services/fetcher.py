from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from urllib.parse import urljoin

def fetch_clean_text(url: str, max_chars: int = 15000) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent="Mozilla/5.0")
        page.goto(url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(3000)
        html = page.content()
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "svg", "iframe"]):
        tag.decompose()

    # inline each link's URL right next to its text, so AI can pick it up
    for a in soup.find_all("a", href=True):
        full_link = urljoin(url, a["href"])
        a.replace_with(f"{a.get_text(strip=True)} [LINK:{full_link}]")

    text = " ".join(soup.get_text().split())
    return text[:max_chars]