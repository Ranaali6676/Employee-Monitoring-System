from pydantic import BaseModel, EmailStr


class EmployeeCreate(BaseModel):
    name: str
    email: EmailStr
    department: str
    designation: str


class EmployeeResponse(EmployeeCreate):
    id: int
    status: str

    class Config:
        from_attributes = True