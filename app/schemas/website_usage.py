from pydantic import BaseModel


class WebsiteUsageCreate(BaseModel):
    employee_id: int
    website: str
    page_title: str
    browser: str