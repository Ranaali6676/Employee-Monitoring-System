from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class ActivityStatus(Base):

    __tablename__ = "activity_status"


    id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        unique=True
    )


    agent_id = Column(
        Integer,
        ForeignKey("agents.id"),
        nullable=True
    )


    status = Column(
        String(50),
        default="Offline"
    )


    idle_seconds = Column(
        Integer,
        default=0
    )


    total_idle_seconds = Column(
        Integer,
        default=0
    )
    last_idle_seconds = Column(
        Integer,
        default=0
    )

    keystrokes = Column(
         Integer,
         default=0
    )

    mouse_events = Column(
        Integer,
        default=0
    )


    last_activity = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    last_idle_date = Column(
      DateTime(timezone=True),
      server_default=func.now()
    )