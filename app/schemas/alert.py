from pydantic import BaseModel
from datetime import datetime


class AlertCreate(BaseModel):

    employee_id:int
    title:str
    message:str
    alert_type:str



class AlertResponse(BaseModel):

    id:int
    employee_id:int
    title:str
    message:str
    alert_type:str
    status:str
    created_at:datetime


    class Config:
        from_attributes=True