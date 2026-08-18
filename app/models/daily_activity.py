from sqlalchemy import Column, Integer, Date, ForeignKey, UniqueConstraint

from app.core.database import Base


class DailyActivity(Base):

    __tablename__ = "daily_activity"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        nullable=False,
        index=True
    )

    activity_date = Column(
        Date,
        nullable=False,
        index=True
    )

    keystrokes = Column(
        Integer,
        default=0,
        nullable=False
    )

    mouse_events = Column(
        Integer,
        default=0,
        nullable=False
    )

    idle_seconds = Column(
        Integer,
        default=0,
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "employee_id",
            "activity_date",
            name="uq_daily_activity_employee_date"
        ),
    )