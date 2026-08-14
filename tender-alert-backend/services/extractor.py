import os, json, time
from google import genai
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

PROMPT = """You are extracting tender/procurement listings from raw government website text.

The text contains inline markers like [LINK:url] right after clickable text — use the nearest [LINK:...] marker associated with each tender's bid number/reference as that tender's specific "link" field.

Return ONLY a JSON array, nothing else — no preamble, no markdown fences.
Each object must have exactly: title, department, deadline, value, location, reference_number, description (max 200 chars), link.
"link" must be the specific URL for that individual tender (from its nearest [LINK:...] marker), not the general listing page.
Use null for missing fields. If no tenders found, return [].

Raw page text:
\"\"\"
{page_text}
\"\"\""""

def extract_tenders(page_text: str, retries: int = 3) -> list:
    prompt = PROMPT.format(page_text=page_text)

    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model="gemini-3.6-flash",
                contents=prompt
            )
            raw = response.text.strip()
            if raw.startswith("```"):
                raw = raw.strip("`").replace("json", "", 1).strip()
            return json.loads(raw)
        except Exception as e:
            print(f"Attempt {attempt+1} failed: {e}")
            if attempt < retries - 1:
                time.sleep(5)  # wait before retrying
            else:
                print("All retries failed.")
                return []