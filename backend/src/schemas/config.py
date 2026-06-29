from pydantic import BaseModel
from typing import Optional

class StatusCreate(BaseModel):
    name: str
    color: str = "#1677ff"

class StatusUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None

class LabelCreate(BaseModel):
    name: str
    color: str = "#1677ff"

class LabelUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None

class ChannelCreate(BaseModel):
    type: str
    config: dict

class ChannelUpdate(BaseModel):
    config: Optional[dict] = None
    is_enabled: Optional[bool] = None

class DndSettingRequest(BaseModel):
    is_enabled: bool
    start_time: Optional[str] = None
    end_time: Optional[str] = None
