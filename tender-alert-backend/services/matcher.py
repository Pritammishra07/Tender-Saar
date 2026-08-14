def match_tenders(tenders: list, keywords: list, location: str = None) -> list:
    matched = []
    for t in tenders:
        text = f"{t.get('title','')} {t.get('description','')}".lower()
        keyword_match = not keywords or any(k.lower() in text for k in keywords)
        location_match = not location or (t.get("location") and location.lower() in t["location"].lower())
        if keyword_match and location_match:
            matched.append(t)
    return matched