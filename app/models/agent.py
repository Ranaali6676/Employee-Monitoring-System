from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class Agent(Base):

    __tablename__ = "agents"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    employee_id = Column(
        Integer,
        ForeignKey("employees.id")
    )

    device_name = Column(
        String
    )

    # Unique identity for this particular Windows installation.
    # Nullable so existing agents continue working.
    installation_id = Column(
        String(100),
        unique=True,
        nullable=True,
        index=True
    )

    agent_key = Column(
        String,
        unique=True
    )

    status = Column(
        String,
        default="Offline"
    )

    last_seen = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )