from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class WorkSessionCreate(BaseModel):
    employee_id: int


class WorkSessionStart(BaseModel):
    employee_id: int


class WorkSessionStop(BaseModel):
    employee_id: int


class WorkSessionResponse(BaseModel):
    id: int
    employee_id: int
    start_time: datetime
    end_time: Optional[datetime] = None
    total_duration: Optional[int] = None
    status: str

    class Config:
        from_attributes = True