from sqlalchemy import and_
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.attendance import Attendance
from app.models.employee import Employee
from app.schemas.attendance import AttendanceCreate, AttendanceResponse


router = APIRouter(
    prefix="/attendance",
    tags=["Attendance"]
)


# ==========================================
# CREATE ATTENDANCE
# ==========================================

@router.post("/", response_model=AttendanceResponse)
def create_attendance(
    attendance: AttendanceCreate,
    db: Session = Depends(get_db)
):

    new_attendance = Attendance(
        employee_id=attendance.employee_id,
        date=attendance.date,
        check_in=attendance.check_in,
        check_out=attendance.check_out,
        working_hours=attendance.working_hours,
        status=attendance.status
    )

    db.add(new_attendance)
    db.commit()
    db.refresh(new_attendance)

    return new_attendance


# ==========================================
# GET ATTENDANCE
# ==========================================

@router.get("/")
def get_attendance(
    employee_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):

    query = (
        db.query(
            Attendance,
            Employee.name,
            Employee.department
        )
        .join(
            Employee,
            Attendance.employee_id == Employee.id
        )
    )

    if employee_id is not None:

        query = query.filter(
            Attendance.employee_id == employee_id
        )

    records = (
        query
        .order_by(
            Attendance.id.desc()
        )
        .all()
    )

    attendance_list = []

    for record, name, department in records:

        attendance_list.append({

            "id": record.id,

            "employee_id": record.employee_id,

            "employee_name": name,

            "department": department,

            "date": record.date,

            "check_in": record.check_in,

            "check_out": record.check_out,

            "working_hours": record.working_hours,

            "status": record.status

        })

    return attendance_list


# ==========================================
# GET TODAY ATTENDANCE
# ==========================================

@router.get("/today")
def get_today_attendance(
    db: Session = Depends(get_db)
):

    today = date.today()

    employees = (
        db.query(Employee)
        .all()
    )

    result = []

    for emp in employees:

        # IMPORTANT:
        # Always get the latest attendance record
        # for this employee and today's date.

        attendance = (
            db.query(Attendance)
            .filter(
                and_(
                    Attendance.employee_id == emp.id,
                    Attendance.date == today
                )
            )
            .order_by(
                Attendance.id.desc()
            )
            .first()
        )

        if attendance:

            result.append({

                "id": attendance.id,

                "employee_id": emp.id,

                "employee_name": emp.name,

                "department": emp.department,

                "date": attendance.date,

                "check_in": attendance.check_in,

                "check_out": attendance.check_out,

                "working_hours": attendance.working_hours,

                "status": attendance.status

            })

        else:

            result.append({

                "id": None,

                "employee_id": emp.id,

                "employee_name": emp.name,

                "department": emp.department,

                "date": today,

                "check_in": None,

                "check_out": None,

                "working_hours": None,

                "status": "Not Marked"

            })

    return result


# ==========================================
# UPDATE ATTENDANCE
# ==========================================

@router.put(
    "/{attendance_id}",
    response_model=AttendanceResponse
)
def update_attendance(
    attendance_id: int,
    attendance: AttendanceCreate,
    db: Session = Depends(get_db)
):

    record = (
        db.query(Attendance)
        .filter(
            Attendance.id == attendance_id
        )
        .first()
    )

    if not record:

        raise HTTPException(
            status_code=404,
            detail="Attendance not found"
        )

    record.employee_id = attendance.employee_id

    record.date = attendance.date

    record.check_in = attendance.check_in

    record.check_out = attendance.check_out

    record.working_hours = attendance.working_hours

    record.status = attendance.status

    db.commit()

    db.refresh(record)

    return record


# ==========================================
# DELETE ATTENDANCE
# ==========================================

@router.delete("/{attendance_id}")
def delete_attendance(
    attendance_id: int,
    db: Session = Depends(get_db)
):

    record = (
        db.query(Attendance)
        .filter(
            Attendance.id == attendance_id
        )
        .first()
    )

    if not record:

        raise HTTPException(
            status_code=404,
            detail="Attendance not found"
        )

    db.delete(record)

    db.commit()

    return {
        "message": "Attendance deleted successfully"
    }