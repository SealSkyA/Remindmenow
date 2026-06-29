from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional
from enum import Enum

class RecurType(str, Enum):
    none = "none"
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"
    custom = "custom"

class MemoCreate(BaseModel):
    title: str
    content: Optional[str] = None
    start_time: Optional[datetime] = None
    due_date: datetime
    status_id: int
    is_recurring: bool = False
    recur_type: Optional[RecurType] = None
    recur_config: Optional[str] = None
    reminder_times: list[datetime] = []
    channel_ids: list[int] = []
    label_ids: list[int] = []

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("标题不能为空")
        return v.strip()

class MemoUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    start_time: Optional[datetime] = None
    due_date: Optional[datetime] = None
    status_id: Optional[int] = None
    is_recurring: Optional[bool] = None
    recur_type: Optional[RecurType] = None
    recur_config: Optional[str] = None
    reminder_times: Optional[list[datetime]] = None
    channel_ids: Optional[list[int]] = None
    label_ids: Optional[list[int]] = None

class ReminderCreate(BaseModel):
    remind_at: datetime

class ReminderUpdate(BaseModel):
    remind_at: Optional[datetime] = None
    is_enabled: Optional[bool] = None

class SnoozeRequest(BaseModel):
    minutes: int = 15

class MemoCommentCreate(BaseModel):
    content: str

class MemoListQuery(BaseModel):
    status: Optional[str] = None
    keyword: Optional[str] = None
    page: int = 1
    size: int = 20

class MemoStats(BaseModel):
    today_total: int = 0
    today_due: int = 0
    overdue: int = 0
