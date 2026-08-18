from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date
from typing import Optional

from app.core.database import get_db

from app.models.employee import Employee
from app.models.agent import Agent
from app.models.screenshot import Screenshot
from app.models.activity_log import ActivityLog
from app.models.website_usage import WebsiteUsage
from app.models.app_usage import AppUsage
from app.models.application_category import ApplicationCategory
from app.models.daily_activity import DailyActivity


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get("/stats")
def dashboard_stats(
    selected_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):

    if selected_date is None:
        selected_date = date.today()


    # =====================================
    # EMPLOYEES
    # =====================================

    total_employees = (
        db.query(Employee)
        .count()
    )


    online_employees = (
        db.query(Agent)
        .filter(
            Agent.status == "Online"
        )
        .count()
    )


    offline_employees = max(
        total_employees - online_employees,
        0
    )


    # =====================================
    # SCREENSHOTS
    # =====================================

    screenshots_today = (
        db.query(Screenshot)
        .filter(
            func.date(
                Screenshot.captured_at
            ) == selected_date
        )
        .count()
    )


    # =====================================
    # ACTIVITY
    # =====================================

    activity_today = (
        db.query(ActivityLog)
        .filter(
            func.date(
                ActivityLog.created_at
            ) == selected_date
        )
        .count()
    )


    # =====================================
    # TOTAL IDLE TIME
    # =====================================

    total_idle_seconds = (
        db.query(
            func.sum(
                DailyActivity.idle_seconds
            )
        )
        .filter(
            DailyActivity.activity_date == selected_date
        )
        .scalar()
    ) or 0


    # =====================================
    # WEBSITES
    # =====================================

    websites_today = (
        db.query(WebsiteUsage)
        .filter(
            func.date(
                WebsiteUsage.start_time
            ) == selected_date
        )
        .count()
    )


    # =====================================
    # APPLICATIONS
    # =====================================

    apps_today = (
        db.query(AppUsage)
        .filter(
            func.date(
                AppUsage.start_time
            ) == selected_date
        )
        .count()
    )


    # =====================================
    # WEBSITE TIME
    # =====================================

    productive_website_time = (
        db.query(
            func.sum(
                WebsiteUsage.duration
            )
        )
        .filter(
            WebsiteUsage.category == "Productive",
            func.date(
                WebsiteUsage.start_time
            ) == selected_date
        )
        .scalar()
    ) or 0


    non_productive_website_time = (
        db.query(
            func.sum(
                WebsiteUsage.duration
            )
        )
        .filter(
            WebsiteUsage.category == "Non Productive",
            func.date(
                WebsiteUsage.start_time
            ) == selected_date
        )
        .scalar()
    ) or 0


    neutral_website_time = (
        db.query(
            func.sum(
                WebsiteUsage.duration
            )
        )
        .filter(
            WebsiteUsage.category == "Neutral",
            func.date(
                WebsiteUsage.start_time
            ) == selected_date
        )
        .scalar()
    ) or 0


    # =====================================
    # APPLICATION TIME BY CATEGORY
    # =====================================

    application_rows = (
        db.query(
            ApplicationCategory.category,
            func.sum(
                AppUsage.duration
            ).label("duration")
        )
        .join(
            ApplicationCategory,
            func.lower(
                ApplicationCategory.application_name
            )
            ==
            func.lower(
                AppUsage.application_name
            )
        )
        .filter(
            func.date(
                AppUsage.start_time
            ) == selected_date
        )
        .group_by(
            ApplicationCategory.category
        )
        .all()
    )


    productive_app_time = 0
    non_productive_app_time = 0
    neutral_app_time = 0


    for category, duration in application_rows:

        duration = duration or 0


        if category == "Productive":

            productive_app_time += duration


        elif category == "Non Productive":

            non_productive_app_time += duration


        elif category == "Neutral":

            neutral_app_time += duration


    # =====================================
    # TOTAL PRODUCTIVE TIME
    # =====================================

    productive_time = (
        productive_app_time
        +
        productive_website_time
    )


    # =====================================
    # TOTAL NON PRODUCTIVE TIME
    # =====================================

    non_productive_time = (
        non_productive_app_time
        +
        non_productive_website_time
    )


    # =====================================
    # TOTAL NEUTRAL TIME
    # =====================================

    neutral_time = (
        neutral_app_time
        +
        neutral_website_time
    )


    # =====================================
    # RESPONSE
    # =====================================

    return {

        "selected_date": str(
            selected_date
        ),

        "total_employees":
            total_employees,

        "online_employees":
            online_employees,

        "offline_employees":
            offline_employees,

        "screenshots_today":
            screenshots_today,

        "activity_today":
            activity_today,

        "total_idle_seconds":
            total_idle_seconds,

        "websites_today":
            websites_today,

        "apps_today":
            apps_today,

        "productive_time":
            productive_time,

        "non_productive_time":
            non_productive_time,

        "neutral_time":
            neutral_time

    }