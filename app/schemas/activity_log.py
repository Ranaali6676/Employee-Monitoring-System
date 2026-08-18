from pydantic import BaseModel
from datetime import datetime


class ActivityLogCreate(BaseModel):

    employee_id:int
    activity:str
    status:str
    duration:int = 0


class ActivityLogResponse(BaseModel):

    id:int
    employee_id:int
    activity:str
    status:str
    created_at:datetime


    class Config:
        from_attributes = True