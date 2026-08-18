from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class Screenshot(Base):

    __tablename__ = "screenshots"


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


    image_path = Column(
        String(255),
        nullable=False
    )


    captured_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )