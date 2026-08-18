from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.core.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    email = Column(String(150), unique=True, nullable=True)

    department = Column(String(100))

    designation = Column(String(100))

    status = Column(String(20), default="Offline")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )