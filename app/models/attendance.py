from sqlalchemy import Column, Integer, String, Date, Time, ForeignKey
from app.core.database import Base


class Attendance(Base):

    __tablename__ = "attendance"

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

    date = Column(
        Date,
        nullable=False
    )

    check_in = Column(Time)

    check_out = Column(Time)

    working_hours = Column(String(20))

    status = Column(
        String(20),
        default="Present"
    )