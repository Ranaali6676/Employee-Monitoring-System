from datetime import date, time
from pydantic import BaseModel


class AttendanceCreate(BaseModel):
    employee_id: int
    date: date
    check_in: time
    check_out: time
    working_hours: str
    status: str


class AttendanceResponse(AttendanceCreate):
    id: int

    class Config:
        from_attributes = True