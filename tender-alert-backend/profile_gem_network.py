from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.on("request", lambda request: print(request.method, request.resource_type, request.url,
                                               request.post_data or "") if request.resource_type in {"xhr", "fetch"} else None)
    page.goto("https://bidplus.gem.gov.in/all-bids", wait_until="domcontentloaded", timeout=30000)
    print(page.locator("select").evaluate_all("els => els.map(e => ({id:e.id,name:e.name,options:[...e.options].map(o=>({text:o.text,value:o.value,selected:o.selected}))}))"))
    page.locator("#searchBid").fill("construction")
    page.evaluate("window.filter.sort='Bid-End-Date-Latest'; window.currentPage=1")
    with page.expect_response(lambda response: response.url.endswith("/all-bids-data") and response.request.method == "POST") as response_info:
        page.locator("button.search_btn").click()
    response = response_info.value
    print("JSON", response.json())
    page.locator("#bidCard .card").first.wait_for(timeout=20000)
    page.get_by_text("Next", exact=True).click()
    page.wait_for_timeout(1000)
    page.wait_for_timeout(1000)
    browser.close()
