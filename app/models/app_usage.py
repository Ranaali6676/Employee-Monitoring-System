from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class AppUsage(Base):

    __tablename__ = "app_usage"


    id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    employee_id = Column(
        Integer,
        ForeignKey("employees.id")
    )


    application_name = Column(
        String
    )


    window_title = Column(
        String,
        nullable=True
    )


    start_time = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


    end_time = Column(
        DateTime(timezone=True),
        nullable=True
    )


    duration = Column(
        Integer,
        default=0
    )
