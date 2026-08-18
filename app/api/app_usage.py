from typing import Optional
from datetime import datetime, timezone, date, time
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.app_usage import AppUsage
from app.models.employee import Employee


router = APIRouter(
    prefix="/app-usage",
    tags=["Application Usage"]
)


# ============================================================
# SETTINGS
# ============================================================

PAKISTAN_TZ = ZoneInfo("Asia/Karachi")


# ============================================================
# UTC NOW
# ============================================================

def utc_now():
    """
    Return current UTC time.

    Database timestamps are treated as UTC.
    """
    return datetime.now(timezone.utc)


# ============================================================
# NORMALIZE UTC
# ============================================================

def normalize_utc(dt):
    """
    Convert datetime to timezone-aware UTC.
    """

    if dt is None:
        return None

    if dt.tzinfo is None:
        return dt.replace(
            tzinfo=timezone.utc
        )

    return dt.astimezone(
        timezone.utc
    )


# ============================================================
# PAKISTAN DATE -> UTC RANGE
# ============================================================

def get_utc_date_range(selected_date: date):
    """
    Convert a Pakistan calendar date into a UTC range.

    Example:

    Pakistan:
        2026-08-17 00:00:00
        to
        2026-08-17 23:59:59

    becomes UTC:

        2026-08-16 19:00:00
        to
        2026-08-17 18:59:59
    """

    start_local = datetime.combine(
        selected_date,
        time.min,
        tzinfo=PAKISTAN_TZ
    )

    end_local = datetime.combine(
        selected_date,
        time.max,
        tzinfo=PAKISTAN_TZ
    )

    start_utc = (
        start_local
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )

    end_utc = (
        end_local
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )

    return start_utc, end_utc


# ============================================================
# UTC -> PAKISTAN
# ============================================================

def to_pakistan_time(dt):

    if dt is None:
        return None

    dt = normalize_utc(dt)

    return dt.astimezone(
        PAKISTAN_TZ
    )


# ============================================================
# START APPLICATION SESSION
# ============================================================

@router.post("/start")
def start_app_usage(

    employee_id: int,

    application_name: str,

    window_title: str = "",

    db: Session = Depends(get_db)

):

    new_usage = AppUsage(

        employee_id=employee_id,

        application_name=application_name,

        window_title=window_title,

        start_time=utc_now(),

        duration=0

    )

    db.add(new_usage)

    db.commit()

    db.refresh(new_usage)

    return {

        "message": "Application started",

        "id": new_usage.id,

        "employee_id": new_usage.employee_id,

        "application_name": new_usage.application_name,

        "window_title": new_usage.window_title,

        "start_time": to_pakistan_time(
            new_usage.start_time
        ),

        "duration": new_usage.duration

    }


# ============================================================
# END APPLICATION SESSION
# ============================================================

@router.post("/end/{usage_id}")
def end_app_usage(

    usage_id: int,

    db: Session = Depends(get_db)

):

    usage = (
        db.query(AppUsage)
        .filter(
            AppUsage.id == usage_id
        )
        .first()
    )

    if not usage:

        return {

            "message": "Record not found"

        }

    usage.end_time = utc_now()

    start_time = normalize_utc(
        usage.start_time
    )

    end_time = normalize_utc(
        usage.end_time
    )

    if not start_time:

        usage.duration = 0

    else:

        difference = (
            end_time -
            start_time
        )

        usage.duration = max(
            0,
            int(
                difference.total_seconds()
            )
        )

    db.commit()

    db.refresh(usage)

    return {

        "message": "Application ended",

        "id": usage.id,

        "employee_id": usage.employee_id,

        "application_name": usage.application_name,

        "start_time": to_pakistan_time(
            usage.start_time
        ),

        "end_time": to_pakistan_time(
            usage.end_time
        ),

        "duration": usage.duration or 0

    }


# ============================================================
# GET APPLICATION USAGE BY EMPLOYEE
# ============================================================

@router.get("/employee/{employee_id}")
def get_employee_app_usage(

    employee_id: int,

    selected_date: Optional[date] = Query(
        None,
        description="Pakistan date in YYYY-MM-DD format"
    ),

    db: Session = Depends(get_db)

):

    query = (
        db.query(AppUsage)
        .filter(
            AppUsage.employee_id == employee_id
        )
    )

    # --------------------------------------------------------
    # DATE FILTER
    # --------------------------------------------------------

    if selected_date:

        start_utc, end_utc = get_utc_date_range(
            selected_date
        )

        query = query.filter(

            AppUsage.start_time >= start_utc,

            AppUsage.start_time <= end_utc

        )

    # --------------------------------------------------------
    # GET DATA
    # --------------------------------------------------------

    usages = (
        query
        .order_by(
            AppUsage.start_time.desc()
        )
        .all()
    )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    result = []

    for usage in usages:

        start_time = to_pakistan_time(
            usage.start_time
        )

        end_time = (
            to_pakistan_time(
                usage.end_time
            )
            if usage.end_time
            else None
        )

        result.append({

            "id": usage.id,

            "employee_id": usage.employee_id,

            "application_name": (
                usage.application_name
            ),

            "window_title": (
                usage.window_title
            ),

            "duration": (
                usage.duration or 0
            ),

            "start_time": start_time,

            "end_time": end_time,

            "date": (
                start_time.date().isoformat()
                if start_time
                else None
            )

        })

    return result


# ============================================================
# GET ALL APPLICATION USAGE
# ============================================================

@router.get("/")
def get_app_usage(

    employee_id: Optional[int] = Query(
        None
    ),

    selected_date: Optional[date] = Query(
        None,
        description="Pakistan date in YYYY-MM-DD format"
    ),

    db: Session = Depends(get_db)

):

    # --------------------------------------------------------
    # BASE QUERY
    # --------------------------------------------------------

    query = (
        db.query(
            AppUsage,
            Employee.name
        )
        .join(
            Employee,
            AppUsage.employee_id == Employee.id
        )
    )

    # --------------------------------------------------------
    # EMPLOYEE FILTER
    # --------------------------------------------------------

    if employee_id is not None:

        query = query.filter(
            AppUsage.employee_id == employee_id
        )

    # --------------------------------------------------------
    # DATE FILTER
    # --------------------------------------------------------

    if selected_date:

        start_utc, end_utc = get_utc_date_range(
            selected_date
        )

        query = query.filter(

            AppUsage.start_time >= start_utc,

            AppUsage.start_time <= end_utc

        )

    # --------------------------------------------------------
    # GET DATA
    # --------------------------------------------------------

    usages = (
        query
        .order_by(
            AppUsage.start_time.desc()
        )
        .limit(500)
        .all()
    )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    result = []

    for usage, employee_name in usages:

        start_time = to_pakistan_time(
            usage.start_time
        )

        end_time = (
            to_pakistan_time(
                usage.end_time
            )
            if usage.end_time
            else None
        )

        result.append({

            "id": usage.id,

            "employee_id": usage.employee_id,

            "application_name": (
                usage.application_name
            ),

            "window_title": (
                usage.window_title
            ),

            "duration": (
                usage.duration or 0
            ),

            "start_time": start_time,

            "end_time": end_time,

            # ------------------------------------------------
            # DATE
            # ------------------------------------------------

            "date": (
                start_time.date().isoformat()
                if start_time
                else None
            ),

            # ------------------------------------------------
            # EMPLOYEE
            # ------------------------------------------------

            "employee": {

                "name": employee_name

            }

        })

    return result