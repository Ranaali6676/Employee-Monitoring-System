from sqlalchemy import Column, Integer, Float, Date, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class Productivity(Base):

    __tablename__ = "productivity"


    id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    employee_id = Column(
        Integer,
        ForeignKey("employees.id")
    )


    work_date = Column(
        Date,
        server_default=func.current_date()
    )


    active_seconds = Column(
        Integer,
        default=0
    )


    idle_seconds = Column(
        Integer,
        default=0
    )


    productivity_score = Column(
        Float,
        default=0
    )