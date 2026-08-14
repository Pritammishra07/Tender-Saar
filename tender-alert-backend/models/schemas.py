from pydantic import BaseModel
from typing import List, Optional

class ScrapeRequest(BaseModel):
    url: str
    source_site: str

class MatchRequest(BaseModel):
    keywords: List[str] = []
    location: Optional[str] = None


class EProcCaptchaRequest(BaseModel):
    keyword: str
    portal: Optional[str] = None


class EProcCaptchaVerifyRequest(BaseModel):
    session_id: str
    captcha: str
