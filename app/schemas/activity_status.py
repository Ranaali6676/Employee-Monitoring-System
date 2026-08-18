from pydantic import BaseModel
from datetime import datetime


class ActivityStatusCreate(BaseModel):

    agent_key: str
    status: str
    idle_seconds: int
    keystrokes:int = 0
    mouse_events: int = 0


class ActivityStatusResponse(BaseModel):

    employee_id: int
    employee_name: str | None
    status: str
    idle_seconds: int
    last_activity: datetime

    class Config:
        from_attributes = True