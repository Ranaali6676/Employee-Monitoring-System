from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class WebsiteUsage(Base):

    __tablename__ = "website_usage"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    employee_id = Column(
        Integer,
        ForeignKey("employees.id")
    )

    website = Column(
        String
    )

    page_title = Column(
        String
    )

    browser = Column(
        String
    )

    category = Column(
        String,
        default="Neutral"
    )

    start_time = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    duration = Column(
        Integer,
        default=0
    )