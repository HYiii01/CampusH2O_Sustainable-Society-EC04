from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel


IssueType = Literal["Empty", "Slow Flow", "Leak"]


class Dispenser(BaseModel):
    id: str
    name: str
    location: str
    floor: str
    water_level: int  # 0 to 100
    reported_status: Optional[str] = None
    last_updated: str

    @property
    def status_key(self) -> str:
        if self.reported_status or self.water_level == 0:
            return "empty"
        if self.water_level < 20:
            return "low"
        return "normal"

    @property
    def status_label(self) -> str:
        if self.reported_status:
            return self.reported_status
        if self.water_level == 0:
            return "Empty / Out of Service"
        if self.water_level < 20:
            return "Low Water"
        return "Available / Normal"


class Report(BaseModel):
    id: str
    dispenser_id: str
    dispenser_name: str
    location: str
    issue_type: IssueType
    notes: str = ""
    timestamp: str
    resolved: bool = False


class ActivityLog(BaseModel):
    id: str
    action: str
    points: int
    timestamp: str


class UserProfile(BaseModel):
    name: str
    email: str
    avatar_url: Optional[str] = None
    points: int = 0
    bottles_saved: int = 0
    refill_count: int = 0
    reports_submitted: int = 0


def now_str() -> str:
    return datetime.now().strftime("%I:%M %p")