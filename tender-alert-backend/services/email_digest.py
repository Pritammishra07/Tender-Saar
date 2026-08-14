import os
import resend
from services.db import supabase
from dotenv import load_dotenv

load_dotenv()
resend.api_key = os.getenv("RESEND_API_KEY")

def build_digest_html(tenders: list) -> str:
    items_html = ""
    for t in tenders:
        kp = t.get("key_points") or {}
        items_html += f"""
        <div style="margin-bottom:20px; padding:15px; border:1px solid #ddd; border-radius:8px;">
          <h3>{t.get('title')}</h3>
          <p><b>Department:</b> {t.get('department') or 'N/A'}</p>
          <p><b>Deadline:</b> {t.get('deadline') or 'N/A'}</p>
          <p><b>Bid End Date:</b> {kp.get('bid_end_date') or 'N/A'}</p>
          <p><b>EMD/Estimated Value:</b> {kp.get('estimated_value_or_emd') or 'N/A'}</p>
          <p><b>Turnover Required:</b> {kp.get('minimum_turnover_required') or 'N/A'}</p>
          <p><a href="{t.get('source_url')}">View Full Tender</a></p>
        </div>
        """
    return f"<h2>Today's Matching Tenders</h2>{items_html}"

def send_daily_digests():
    users = supabase.table("user_preferences").select("*").execute().data

    # pichle 24 ghante ke naye tenders
    all_new_tenders = supabase.table("tenders").select("*").execute().data

    for user in users:
        keywords = user.get("keywords") or []
        department = user.get("department")

        matched = []
        for t in all_new_tenders:
            text = f"{t.get('title','')} {t.get('description','')}".lower()
            keyword_match = not keywords or any(k.lower() in text for k in keywords)
            dept_match = not department or (t.get("department") and department.lower() in t["department"].lower())
            if keyword_match and dept_match:
                matched.append(t)

        if matched:
            html = build_digest_html(matched)
            resend.Emails.send({
                "from": "tenders@yourdomain.com",
                "to": user["email"],
                "subject": f"Tender Alert: {len(matched)} new matches for you",
                "html": html
            })
            print(f"Sent digest to {user['email']} with {len(matched)} tenders")