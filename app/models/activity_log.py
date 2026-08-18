from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class ActivityLog(Base):

    __tablename__ = "activity_logs"


    id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        nullable=False
    )


    activity = Column(
        String(255),
        nullable=False
    )


    status = Column(
        String(50),
        default="Active"
    )

    duration = Column(
        Integer,
        default=0
    )


    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )