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


class LiveTenderSummaryRequest(BaseModel):
    title: str
    department: Optional[str] = None
    deadline: Optional[str] = None
    reference_number: Optional[str] = None
    description: Optional[str] = None
    source_url: Optional[str] = None
    source_site: Optional[str] = None
    key_points: Optional[dict] = None
    document_token: Optional[str] = None
    document_url: Optional[str] = None
    detail_token: Optional[str] = None


class IrepsOtpRequest(BaseModel):
    keyword: str
    mobile: str


class IrepsOtpVerifyRequest(BaseModel):
    session_id: str
    otp: str
    captcha: Optional[str] = None


class IrepsOtpSendRequest(BaseModel):
    session_id: str
    captcha: str
