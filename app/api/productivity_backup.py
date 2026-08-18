from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date
from typing import Optional

from app.core.database import get_db

from app.models.employee import Employee
from app.models.activity_log import ActivityLog
from app.models.app_usage import AppUsage
from app.models.website_usage import WebsiteUsage
from app.models.activity_status import ActivityStatus
from app.models.agent import Agent
from app.models.application_category import ApplicationCategory
from app.models.website_category import WebsiteCategory
from app.models.daily_activity import DailyActivity


router = APIRouter(
    prefix="/productivity",
    tags=["Productivity"]
)


# ============================================================
# HELPER — GET SELECTED DATE
# ============================================================

def get_selected_date(selected_date: Optional[date]) -> date:

    if selected_date is None:
        return date.today()

    return selected_date


# ============================================================
# HELPER — GET EMPLOYEE
# ============================================================

def get_employee(
    employee_id: int,
    db: Session
):

    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return employee


# ============================================================
# PRODUCTIVITY SUMMARY
# ============================================================

@router.get("/")
def productivity_summary(
    selected_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):

    selected_date = get_selected_date(selected_date)

    employees = db.query(Employee).all()

    result = []

    for emp in employees:

    # ====================================================
    # LIVE STATUS
    # ====================================================

        activity = (
            db.query(ActivityStatus)
            .filter(
               ActivityStatus.employee_id == emp.id
            )
            .first()
        )

        daily_activity = (
            db.query(DailyActivity)
            .filter(
                DailyActivity.employee_id == emp.id,
                DailyActivity.activity_date == selected_date
            )
            .first()
        )

        keystrokes = (
            daily_activity.keystrokes
            if daily_activity
            else 0
            ) or 0

        mouse_events = (
            daily_activity.mouse_events
            if daily_activity
            else 0
            ) or 0

    current_status = "Offline"

    if agent and agent.status == "Online":

        current_status = (
            activity.status
            if activity
            else "Active"
        )

        # ====================================================
        # ACTIVE LOGS
        # ====================================================

        active_logs = (
            db.query(ActivityLog)
            .filter(
                ActivityLog.employee_id == emp.id,
                ActivityLog.status == "Active",
                func.date(ActivityLog.created_at) == selected_date
            )
            .count()
        )

        # ====================================================
        # IDLE LOGS
        # ====================================================

        idle_logs = (
            db.query(ActivityLog)
            .filter(
                ActivityLog.employee_id == emp.id,
                ActivityLog.status == "Idle",
                func.date(ActivityLog.created_at) == selected_date
            )
            .count()
        )

        # ====================================================
        # APP TIME
        # ====================================================

        app_time = (
            db.query(func.sum(AppUsage.duration))
            .filter(
                AppUsage.employee_id == emp.id,
                func.date(AppUsage.start_time) == selected_date
            )
            .scalar()
        ) or 0

        # ====================================================
        # WEBSITE TIME
        # ====================================================

        website_time = (
            db.query(func.sum(WebsiteUsage.duration))
            .filter(
                WebsiteUsage.employee_id == emp.id,
                func.date(WebsiteUsage.start_time) == selected_date
            )
            .scalar()
        ) or 0

        # ====================================================
        # IDLE TIME
        # ====================================================

        idle_time = (
            db.query(func.sum(ActivityLog.duration))
            .filter(
                ActivityLog.employee_id == emp.id,
                ActivityLog.status == "Idle",
                func.date(ActivityLog.created_at) == selected_date
            )
            .scalar()
        ) or 0

        # ====================================================
        # PRODUCTIVITY CATEGORIES
        # ====================================================

        productive_time = 0
        non_productive_time = 0
        neutral_time = 0

        # ====================================================
        # APPLICATION CATEGORIES
        # ====================================================

        app_records = (
            db.query(
                AppUsage.application_name,
                func.sum(AppUsage.duration)
            )
            .filter(
                AppUsage.employee_id == emp.id,
                func.date(AppUsage.start_time) == selected_date
            )
            .group_by(
                AppUsage.application_name
            )
            .all()
        )

        for application_name, duration in app_records:

            duration = duration or 0

            category = (
                db.query(ApplicationCategory)
                .filter(
                    ApplicationCategory.application_name
                    == application_name
                )
                .first()
            )

            if category:

                if category.category == "Productive":

                    productive_time += duration

                elif category.category == "Non Productive":

                    non_productive_time += duration

                else:

                    neutral_time += duration

            else:

                neutral_time += duration

        # ====================================================
        # WEBSITE CATEGORIES
        # ====================================================

        website_records = (
            db.query(
                WebsiteUsage.website,
                func.sum(WebsiteUsage.duration)
            )
            .filter(
                WebsiteUsage.employee_id == emp.id,
                func.date(WebsiteUsage.start_time) == selected_date
            )
            .group_by(
                WebsiteUsage.website
            )
            .all()
        )

        for website, duration in website_records:

            duration = duration or 0

            if not website:

                neutral_time += duration
                continue

            domain = (
                website
                .lower()
                .replace("www.", "")
                .strip()
            )

            category = (
                db.query(WebsiteCategory)
                .filter(
                    WebsiteCategory.website == domain
                )
                .first()
            )

            if category:

                if category.category == "Productive":

                    productive_time += duration

                elif category.category == "Non Productive":

                    non_productive_time += duration

                else:

                    neutral_time += duration

            else:

                neutral_time += duration

        # ====================================================
        # PRODUCTIVITY SCORE
        # ====================================================

        total_time = app_time + website_time

        if total_time > 0:

            active_time = max(
                0,
                total_time - idle_time
            )

            time_score = (
                active_time / total_time
            ) * 100

        else:

            time_score = 0

        # ====================================================
        # KEYBOARD SCORE
        # ====================================================

        keyboard_score = min(
            keystrokes / 50,
            100
        )

        # ====================================================
        # MOUSE SCORE
        # ====================================================

        mouse_score = min(
            mouse_events / 200,
            100
        )

        # ====================================================
        # FINAL PRODUCTIVITY
        # ====================================================

        productivity = round(
            (time_score * 0.5)
            +
            (keyboard_score * 0.25)
            +
            (mouse_score * 0.25)
        )

        # ====================================================
        # RESULT
        # ====================================================

        result.append({

            "employee_id": emp.id,

            "employee_name": emp.name,

            "active_logs": active_logs,

            "idle_logs": idle_logs,

            "app_time_seconds": app_time,

            "website_time_seconds": website_time,

            "idle_seconds": idle_time,

            "productive_seconds": productive_time,

            "non_productive_seconds": non_productive_time,

            "neutral_seconds": neutral_time,

            "productivity": productivity,

            "current_status": current_status,

            "keystrokes": keystrokes,

            "mouse_events": mouse_events,

            "time_score": round(time_score)

        })

    return {

        "selected_date": str(selected_date),

        "total_employees": len(employees),

        "data": result

    }


# ============================================================
# EMPLOYEE PRODUCTIVITY DETAIL
# ============================================================

@router.get("/employee/{employee_id}")
def employee_productivity(
    employee_id: int,
    selected_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):

    selected_date = get_selected_date(selected_date)

    employee = get_employee(
        employee_id,
        db
    )

    # ========================================================
    # LIVE STATUS
    # ========================================================

    daily_activity = (
             db.query(DailyActivity)
            .filter(
                DailyActivity.employee_id == employee_id,
                DailyActivity.activity_date == selected_date
        )
        .first()
        )

    keystrokes = (
            daily_activity.keystrokes
            if daily_activity
            else 0
        ) or 0

    mouse_events = (
            daily_activity.mouse_events
            if daily_activity
            else 0
        ) or 0

   # ========================================================
# DATE-WISE KEYBOARD / MOUSE
# ========================================================

    from app.models.daily_activity import DailyActivity

    current_status = "Offline"

    if agent and agent.status == "Online":

        current_status = (
            activity.status
            if activity
            else "Active"
        )

    # ========================================================
    # ACTIVE LOGS
    # ========================================================

    active_logs = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id == employee_id,
            ActivityLog.status == "Active",
            func.date(ActivityLog.created_at) == selected_date
        )
        .count()
    )

    # ========================================================
    # IDLE LOGS
    # ========================================================

    idle_logs = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id == employee_id,
            ActivityLog.status == "Idle",
            func.date(ActivityLog.created_at) == selected_date
        )
        .count()
    )

    # ========================================================
    # APP TIME
    # ========================================================

    app_time = (
        db.query(func.sum(AppUsage.duration))
        .filter(
            AppUsage.employee_id == employee_id,
            func.date(AppUsage.start_time) == selected_date
        )
        .scalar()
    ) or 0

    # ========================================================
    # WEBSITE TIME
    # ========================================================

    website_time = (
        db.query(func.sum(WebsiteUsage.duration))
        .filter(
            WebsiteUsage.employee_id == employee_id,
            func.date(WebsiteUsage.start_time) == selected_date
        )
        .scalar()
    ) or 0

    # ========================================================
    # IDLE TIME
    # ========================================================

    idle_time = (
        db.query(func.sum(ActivityLog.duration))
        .filter(
            ActivityLog.employee_id == employee_id,
            ActivityLog.status == "Idle",
            func.date(ActivityLog.created_at) == selected_date
        )
        .scalar()
    ) or 0

    # ========================================================
    # PRODUCTIVE / NON PRODUCTIVE / NEUTRAL
    # ========================================================

    productive_time = 0
    non_productive_time = 0
    neutral_time = 0

    # ========================================================
    # APPLICATIONS
    # ========================================================

    applications = []

    app_records = (
        db.query(
            AppUsage.application_name,
            func.sum(AppUsage.duration)
        )
        .filter(
            AppUsage.employee_id == employee_id,
            func.date(AppUsage.start_time) == selected_date
        )
        .group_by(
            AppUsage.application_name
        )
        .all()
    )

    for application_name, duration in app_records:

        duration = duration or 0

        category = (
            db.query(ApplicationCategory)
            .filter(
                ApplicationCategory.application_name
                == application_name
            )
            .first()
        )

        category_name = (
            category.category
            if category
            else "Neutral"
        )

        if category_name == "Productive":

            productive_time += duration

        elif category_name == "Non Productive":

            non_productive_time += duration

        else:

            neutral_time += duration

        applications.append({

            "application": application_name,

            "duration": duration,

            "category": category_name

        })

    # ========================================================
    # WEBSITES
    # ========================================================

    websites = []

    website_records = (
        db.query(
            WebsiteUsage.website,
            func.sum(WebsiteUsage.duration)
        )
        .filter(
            WebsiteUsage.employee_id == employee_id,
            func.date(WebsiteUsage.start_time) == selected_date
        )
        .group_by(
            WebsiteUsage.website
        )
        .all()
    )

    for website, duration in website_records:

        duration = duration or 0

        if not website:

            category_name = "Neutral"

        else:

            domain = (
                website
                .lower()
                .replace("www.", "")
                .strip()
            )

            category = (
                db.query(WebsiteCategory)
                .filter(
                    WebsiteCategory.website == domain
                )
                .first()
            )

            category_name = (
                category.category
                if category
                else "Neutral"
            )

        if category_name == "Productive":

            productive_time += duration

        elif category_name == "Non Productive":

            non_productive_time += duration

        else:

            neutral_time += duration

        websites.append({

            "website": website,

            "duration": duration,

            "category": category_name

        })

    # ========================================================
    # PRODUCTIVITY SCORE
    # ========================================================

    total_time = app_time + website_time

    if total_time > 0:

        active_time = max(
            0,
            total_time - idle_time
        )

        time_score = (
            active_time / total_time
        ) * 100

    else:

        time_score = 0

    keyboard_score = min(
        keystrokes / 50,
        100
    )

    mouse_score = min(
        mouse_events / 200,
        100
    )

    productivity = round(
        (time_score * 0.5)
        +
        (keyboard_score * 0.25)
        +
        (mouse_score * 0.25)
    )

    # ========================================================
    # RESPONSE
    # ========================================================

    return {

        "employee_id": employee.id,

        "employee_name": employee.name,

        "email": employee.email,

        "department": employee.department,

        "designation": employee.designation,

        "selected_date": str(selected_date),

        "current_status": current_status,

        "active_logs": active_logs,

        "idle_logs": idle_logs,

        "app_time_seconds": app_time,

        "website_time_seconds": website_time,

        "idle_seconds": idle_time,

        "productive_seconds": productive_time,

        "non_productive_seconds": non_productive_time,

        "neutral_seconds": neutral_time,

        "keystrokes": keystrokes,

        "mouse_events": mouse_events,

        "time_score": round(time_score),

        "productivity": productivity,

        "applications": applications,

        "websites": websites

    }


# ============================================================
# EMPLOYEE APPLICATIONS
# ============================================================

@router.get("/employee/{employee_id}/applications")
def employee_applications(
    employee_id: int,
    selected_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):

    selected_date = get_selected_date(selected_date)

    get_employee(
        employee_id,
        db
    )

    apps = (
        db.query(
            AppUsage.application_name,
            func.sum(AppUsage.duration).label("time")
        )
        .filter(
            AppUsage.employee_id == employee_id,
            func.date(AppUsage.start_time) == selected_date
        )
        .group_by(
            AppUsage.application_name
        )
        .all()
    )

    result = []

    for app, duration in apps:

        category = (
            db.query(ApplicationCategory)
            .filter(
                ApplicationCategory.application_name == app
            )
            .first()
        )

        result.append({

            "application": app,

            "duration": duration or 0,

            "category": (
                category.category
                if category
                else "Neutral"
            )

        })

    return {

        "employee_id": employee_id,

        "selected_date": str(selected_date),

        "applications": result

    }


# ============================================================
# EMPLOYEE WEBSITES
# ============================================================

@router.get("/employee/{employee_id}/websites")
def employee_websites(
    employee_id: int,
    selected_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):

    selected_date = get_selected_date(selected_date)

    get_employee(
        employee_id,
        db
    )

    websites = (
        db.query(
            WebsiteUsage.website,
            func.sum(WebsiteUsage.duration).label("time")
        )
        .filter(
            WebsiteUsage.employee_id == employee_id,
            func.date(WebsiteUsage.start_time) == selected_date
        )
        .group_by(
            WebsiteUsage.website
        )
        .all()
    )

    result = []

    for website, duration in websites:

        if website:

            domain = (
                website
                .lower()
                .replace("www.", "")
                .strip()
            )

            category = (
                db.query(WebsiteCategory)
                .filter(
                    WebsiteCategory.website == domain
                )
                .first()
            )

        else:

            category = None

        result.append({

            "website": website,

            "duration": duration or 0,

            "category": (
                category.category
                if category
                else "Neutral"
            )

        })

    return {

        "employee_id": employee_id,

        "selected_date": str(selected_date),

        "websites": result

    }