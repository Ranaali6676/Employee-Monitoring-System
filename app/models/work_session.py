from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class WorkSession(Base):

    __tablename__ = "work_sessions"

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

    start_time = Column(
        DateTime,
        server_default=func.now()
    )

    end_time = Column(
        DateTime,
        nullable=True
    )

    # Total actual working time in seconds
    working_seconds = Column(
        Integer,
        default=0
    )

    # Total break time in seconds
    break_seconds = Column(
        Integer,
        default=0
    )

    # Time worked after 8 regular hours
    overtime_seconds = Column(
        Integer,
        default=0
    )

    # Last time keyboard/mouse activity was received
    last_activity = Column(
        DateTime,
        nullable=True
    )

    # Last time agent heartbeat was received
    last_heartbeat = Column(
        DateTime,
        nullable=True
    )

    # Existing display fields
    working_hours = Column(
        String(20),
        nullable=True
    )

    overtime = Column(
        String(20),
        default="0 min"
    )

    status = Column(
        String(20),
        default="Running"
    )