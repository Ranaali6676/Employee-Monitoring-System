from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from datetime import datetime

from app.core.database import Base


class Alert(Base):

    __tablename__ = "alerts"


    id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    employee_id = Column(
        Integer,
        ForeignKey("employees.id")
    )


    title = Column(
        String(100)
    )


    message = Column(
        String(255)
    )


    alert_type = Column(
        String(50)
    )


    status = Column(
        String(20),
        default="Unread"
    )


    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )