from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date
from app.models.employee import Employee

from app.core.database import get_db
from app.models.activity_log import ActivityLog
from app.schemas.activity_log import (
    ActivityLogCreate,
    ActivityLogResponse
)


router = APIRouter(
    prefix="/activity-logs",
    tags=["Activity Logs"]
)


# =========================
# CREATE ACTIVITY LOG
# =========================

@router.post("/", response_model=ActivityLogResponse)
def create_activity(

    activity: ActivityLogCreate,

    db: Session = Depends(get_db)

):

    new_activity = ActivityLog(

        employee_id=activity.employee_id,

        activity=activity.activity,

        status=activity.status,

        duration=activity.duration

    )


    db.add(new_activity)

    db.commit()

    db.refresh(new_activity)


    return new_activity



# =========================
# GET EMPLOYEE ACTIVITY LOGS
# LAST 150 RECORDS
# =========================

@router.get("/employee/{employee_id}")
def get_employee_activity_logs(

    employee_id: int,

    db: Session = Depends(get_db)

):

    logs = (

        db.query(ActivityLog)

        .filter(
            ActivityLog.employee_id == employee_id
        )

        .order_by(
            ActivityLog.id.desc()
        )

        .limit(150)

        .all()

    )


    return logs



# =========================
# GET ALL ACTIVITY LOGS
# LAST 150 RECORDS
# =========================

@router.get("/")
def get_activity_logs(

    employee_id: Optional[int] = Query(None),

    db: Session = Depends(get_db)

):

    query = db.query(ActivityLog)


    if employee_id is not None:

        query = query.filter(

            ActivityLog.employee_id == employee_id

        )


    logs = (

        query

        .order_by(
            ActivityLog.id.desc()
        )

        .limit(150)

        .all()

    )


    return logs



# =========================
# DELETE ACTIVITY LOG
# =========================

@router.delete("/{activity_id}")
def delete_activity(

    activity_id: int,

    db: Session = Depends(get_db)

):

    record = (

        db.query(ActivityLog)

        .filter(
            ActivityLog.id == activity_id
        )

        .first()

    )


    if not record:

        raise HTTPException(

            status_code=404,

            detail="Activity not found"

        )


    db.delete(record)

    db.commit()


    return {

        "message": "Activity deleted successfully"

    }

@router.get("/idle-summary")
def idle_summary(
    employee_id: Optional[int] = Query(None),
    selected_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):

    query = (
        db.query(
            Employee.name.label("employee_name"),
            func.sum(ActivityLog.duration).label("idle_seconds")
        )
        .join(
            ActivityLog,
            Employee.id == ActivityLog.employee_id
        )
        .filter(
            ActivityLog.status == "Idle"
        )
    )


    if employee_id:
        query = query.filter(
            ActivityLog.employee_id == employee_id
        )


    if selected_date:
        query = query.filter(
            func.date(ActivityLog.created_at) == selected_date
        )


    result = (
        query
        .group_by(Employee.name)
        .all()
    )


    return [
        {
            "employee_name": row.employee_name,
            "idle_seconds": row.idle_seconds or 0
        }
        for row in result
    ]