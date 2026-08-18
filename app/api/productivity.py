from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, datetime, timedelta, time, timezone
from typing import Optional, List, Dict, Any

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
# HELPERS
# ============================================================

def get_selected_date(selected_date: Optional[date]) -> date:

    if selected_date is None:
        return date.today()

    return selected_date


# ============================================================
# GET EMPLOYEE
# ============================================================

def get_employee(
    employee_id: int,
    db: Session
):

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    if not employee:

        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return employee


# ============================================================
# DATE RANGE
# ============================================================

def get_date_range(
    selected_date: date
):

    start_datetime = datetime.combine(
        selected_date,
        time.min,
        tzinfo=timezone.utc
    )

    end_datetime = (
        start_datetime
        + timedelta(days=1)
    )

    return start_datetime, end_datetime


# ============================================================
# CATEGORY NORMALIZATION
# ============================================================

def normalize_category(category):

    if not category:
        return "Neutral"

    value = str(category).strip().lower()

    if value == "productive":
        return "Productive"

    if value in [
        "non productive",
        "non_productive",
        "nonproductive"
    ]:
        return "Non Productive"

    return "Neutral"


# ============================================================
# APPLICATION CATEGORY
# ============================================================

def get_application_category(
    application_name,
    db: Session
):

    if not application_name:
        return "Neutral"

    category = (
        db.query(ApplicationCategory)
        .filter(
            func.lower(
                ApplicationCategory.application_name
            )
            ==
            func.lower(
                application_name
            )
        )
        .first()
    )

    if not category:
        return "Neutral"

    return normalize_category(
        category.category
    )


# ============================================================
# WEBSITE CATEGORY
# ============================================================

def get_website_category(
    website,
    db: Session
):

    if not website:
        return "Neutral"

    domain = (
        str(website)
        .lower()
        .replace("www.", "")
        .strip()
    )

    category = (
        db.query(WebsiteCategory)
        .filter(
            func.lower(
                WebsiteCategory.website
            )
            ==
            domain
        )
        .first()
    )

    if not category:
        return "Neutral"

    return normalize_category(
        category.category
    )


# ============================================================
# CREATE INTERVAL
# ============================================================

def create_interval(
    start_datetime,
    duration,
    end_datetime=None
):
    """
    Create a usage interval safely.

    Prevents abnormal usage records from creating extremely
    long intervals. A single App/Website record is capped
    to a maximum of 30 minutes.

    Overlapping records are handled later by merge_intervals().
    """

    if not start_datetime:
        return None

    try:
        duration = float(duration or 0)
    except (TypeError, ValueError):
        duration = 0

    if duration <= 0:
        return None

    start = start_datetime

    # --------------------------------------------------------
    # Maximum duration allowed for one usage record
    # --------------------------------------------------------
    MAX_SINGLE_INTERVAL = 30 * 60  # 30 minutes

    # --------------------------------------------------------
    # Prefer actual end_time if available
    # --------------------------------------------------------
    if end_datetime and end_datetime > start:

        actual_duration = (
            end_datetime - start
        ).total_seconds()

        # Prevent abnormal end_time records
        actual_duration = min(
            actual_duration,
            MAX_SINGLE_INTERVAL
        )

        end = (
            start +
            timedelta(
                seconds=actual_duration
            )
        )

    else:

        duration = min(
            duration,
            MAX_SINGLE_INTERVAL
        )

        end = (
            start +
            timedelta(
                seconds=duration
            )
        )

    if end <= start:
        return None

    return {
        "start": start,
        "end": end
    }


# ============================================================
# MERGE INTERVALS
# ============================================================

def merge_intervals(
    intervals: List[Dict[str, Any]]
):

    if not intervals:
        return []

    valid_intervals = []

    for item in intervals:

        if not item:
            continue

        start = item.get("start")
        end = item.get("end")

        if not start or not end:
            continue

        if end <= start:
            continue

        valid_intervals.append({
            "start": start,
            "end": end
        })

    if not valid_intervals:
        return []

    valid_intervals.sort(
        key=lambda x: x["start"]
    )

    merged = []

    current_start = valid_intervals[0]["start"]
    current_end = valid_intervals[0]["end"]

    for item in valid_intervals[1:]:

        start = item["start"]
        end = item["end"]

        # ----------------------------------------------------
        # Overlap OR touching intervals
        # ----------------------------------------------------

        if start <= current_end:

            if end > current_end:
                current_end = end

        else:

            merged.append({
                "start": current_start,
                "end": current_end
            })

            current_start = start
            current_end = end

    merged.append({
        "start": current_start,
        "end": current_end
    })

    return merged


# ============================================================
# INTERVAL DURATION
# ============================================================

def interval_seconds(interval):

    if not interval:
        return 0

    seconds = (
        interval["end"]
        - interval["start"]
    ).total_seconds()

    return max(
        0,
        int(seconds)
    )


# ============================================================
# TOTAL INTERVAL SECONDS
# ============================================================

def total_interval_seconds(
    intervals
):

    return sum(
        interval_seconds(item)
        for item in intervals
    )


# ============================================================
# SUBTRACT INTERVALS
# ============================================================

def subtract_intervals(
    source_intervals,
    remove_intervals
):

    if not source_intervals:
        return []

    if not remove_intervals:
        return source_intervals

    remove_intervals = merge_intervals(
        remove_intervals
    )

    result = []

    for source in source_intervals:

        pieces = [{
            "start": source["start"],
            "end": source["end"]
        }]

        for remove in remove_intervals:

            new_pieces = []

            for piece in pieces:

                piece_start = piece["start"]
                piece_end = piece["end"]

                remove_start = remove["start"]
                remove_end = remove["end"]

                # No overlap
                if (
                    remove_end <= piece_start
                    or
                    remove_start >= piece_end
                ):

                    new_pieces.append(
                        piece
                    )

                    continue

                # Left side
                if remove_start > piece_start:

                    new_pieces.append({
                        "start": piece_start,
                        "end": remove_start
                    })

                # Right side
                if remove_end < piece_end:

                    new_pieces.append({
                        "start": remove_end,
                        "end": piece_end
                    })

            pieces = new_pieces

            if not pieces:
                break

        result.extend(
            pieces
        )

    return result


# ============================================================
# CLIP INTERVAL TO SELECTED DATE
# ============================================================

def clip_interval(
    interval,
    day_start,
    day_end
):

    if not interval:
        return None

    start = max(
        interval["start"],
        day_start
    )

    end = min(
        interval["end"],
        day_end
    )

    if end <= start:
        return None

    return {
        "start": start,
        "end": end
    }


# ============================================================
# GET OVERLAPPING USAGE ROWS
#
# IMPORTANT:
#
# We don't only check start_time.
#
# A session can start on the previous day and continue
# into the selected day.
# ============================================================

def get_app_rows_for_day(
    employee_id: int,
    day_start,
    day_end,
    db: Session
):

    rows = (
        db.query(AppUsage)
        .filter(
            AppUsage.employee_id == employee_id,

            AppUsage.start_time < day_end
        )
        .all()
    )

    result = []

    for app in rows:

        interval = create_interval(
            app.start_time,
            app.duration,
            app.end_time
        )

        if not interval:
            continue

        clipped = clip_interval(
            interval,
            day_start,
            day_end
        )

        if clipped:
            result.append(
                (app, clipped)
            )

    return result


# ============================================================
# GET OVERLAPPING WEBSITE ROWS
# ============================================================

def get_website_rows_for_day(
    employee_id: int,
    day_start,
    day_end,
    db: Session
):

    rows = (
        db.query(WebsiteUsage)
        .filter(
            WebsiteUsage.employee_id == employee_id,

            WebsiteUsage.start_time < day_end
        )
        .all()
    )

    result = []

    for website in rows:

        interval = create_interval(
            website.start_time,
            website.duration
        )

        if not interval:
            continue

        clipped = clip_interval(
            interval,
            day_start,
            day_end
        )

        if clipped:
            result.append(
                (website, clipped)
            )

    return result


# ============================================================
# GET IDLE INTERVALS
# ============================================================

def get_idle_intervals(
    employee_id: int,
    day_start,
    day_end,
    db: Session
):

    rows = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id == employee_id,

            ActivityLog.status == "Idle",

            ActivityLog.created_at < day_end
        )
        .all()
    )

    intervals = []

    for idle in rows:

        interval = create_interval(
            idle.created_at,
            idle.duration
        )

        if not interval:
            continue

        clipped = clip_interval(
            interval,
            day_start,
            day_end
        )

        if clipped:

            intervals.append(
                clipped
            )

    return merge_intervals(
        intervals
    )


# ============================================================
# BUILD CATEGORY TIMELINE
#
# Website has priority over application.
#
# This means:
#
# Chrome 10:00-11:00
# ChatGPT 10:10-10:40
#
# The overlapping 30 minutes is counted only once.
# ============================================================

def build_category_timeline(
    app_intervals,
    website_intervals
):

    events = []

    for item in app_intervals:

        events.append({

            "start":
                item["start"],

            "end":
                item["end"],

            "category":
                item["category"],

            "source":
                "application"
        })

    for item in website_intervals:

        events.append({

            "start":
                item["start"],

            "end":
                item["end"],

            "category":
                item["category"],

            "source":
                "website"
        })

    if not events:
        return {
            "productive": [],
            "non_productive": [],
            "neutral": []
        }

    points = set()

    for item in events:

        points.add(
            item["start"]
        )

        points.add(
            item["end"]
        )

    points = sorted(points)

    productive = []
    non_productive = []
    neutral = []

    for i in range(
        len(points) - 1
    ):

        segment_start = points[i]
        segment_end = points[i + 1]

        if segment_end <= segment_start:
            continue

        active = [

            item

            for item in events

            if (
                item["start"] <= segment_start
                and
                item["end"] >= segment_end
            )
        ]

        if not active:
            continue

        # ----------------------------------------------------
        # Website priority
        # ----------------------------------------------------

        website_active = [

            item

            for item in active

            if item["source"] == "website"
        ]

        if website_active:

            selected = website_active[-1]

        else:

            selected = active[-1]

        segment = {

            "start":
                segment_start,

            "end":
                segment_end
        }

        category = selected["category"]

        if category == "Productive":

            productive.append(
                segment
            )

        elif category == "Non Productive":

            non_productive.append(
                segment
            )

        else:

            neutral.append(
                segment
            )

    return {

        "productive":
            merge_intervals(
                productive
            ),

        "non_productive":
            merge_intervals(
                non_productive
            ),

        "neutral":
            merge_intervals(
                neutral
            )
    }


# ============================================================
# CALCULATE EMPLOYEE PRODUCTIVITY
# ============================================================

def calculate_employee_productivity(
    employee_id: int,
    selected_date: date,
    db: Session
):

    employee = get_employee(
        employee_id,
        db
    )

    day_start, day_end = get_date_range(
        selected_date
    )

    # ========================================================
    # LIVE STATUS
    # ========================================================

    activity = (
        db.query(ActivityStatus)
        .filter(
            ActivityStatus.employee_id
            == employee_id
        )
        .first()
    )

    agent = (
        db.query(Agent)
        .filter(
            Agent.employee_id
            == employee_id
        )
        .order_by(
            Agent.id.desc()
        )
        .first()
    )

    current_status = "Offline"

    if agent and agent.status == "Online":

        current_status = (
            activity.status
            if activity
            else "Active"
        )

    # ========================================================
    # DAILY ACTIVITY
    # ========================================================

    daily_activity = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.employee_id
            == employee_id,

            DailyActivity.activity_date
            == selected_date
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
    # ACTIVE LOGS
    # ========================================================

    active_logs = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id
            == employee_id,

            ActivityLog.status
            == "Active",

            ActivityLog.created_at >= day_start,

            ActivityLog.created_at < day_end
        )
        .count()
    )

    # ========================================================
    # IDLE LOGS
    # ========================================================

    idle_logs = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id
            == employee_id,

            ActivityLog.status
            == "Idle",

            ActivityLog.created_at >= day_start,

            ActivityLog.created_at < day_end
        )
        .count()
    )

    # ========================================================
    # APP USAGE
    # ========================================================

    app_rows = get_app_rows_for_day(
        employee_id,
        day_start,
        day_end,
        db
    )

    app_intervals = []
    applications = []

    for app, interval in app_rows:

        category = get_application_category(
            app.application_name,
            db
        )

        app_intervals.append({

            "start":
                interval["start"],

            "end":
                interval["end"],

            "category":
                category
        })

        applications.append({

            "application":
                app.application_name,

            "start":
                interval["start"],

            "end":
                interval["end"],

            "duration":
                interval_seconds(interval),

            "category":
                category
        })

    # ========================================================
    # WEBSITE USAGE
    # ========================================================

    website_rows = get_website_rows_for_day(
        employee_id,
        day_start,
        day_end,
        db
    )

    website_intervals = []
    websites = []

    for website, interval in website_rows:

        category = get_website_category(
            website.website,
            db
        )

        website_intervals.append({

            "start":
                interval["start"],

            "end":
                interval["end"],

            "category":
                category
        })

        websites.append({

            "website":
                website.website,

            "start":
                interval["start"],

            "end":
                interval["end"],

            "duration":
                interval_seconds(interval),

            "category":
                category
        })

    # ========================================================
    # APP TIME
    #
    # Merge overlapping application sessions.
    # ========================================================

    merged_app_intervals = merge_intervals(
        [
            {
                "start": item["start"],
                "end": item["end"]
            }

            for item in app_intervals
        ]
    )

    app_time = total_interval_seconds(
        merged_app_intervals
    )

    # ========================================================
    # WEBSITE TIME
    #
    # Merge overlapping website sessions.
    # ========================================================

    merged_website_intervals = merge_intervals(
        [
            {
                "start": item["start"],
                "end": item["end"]
            }

            for item in website_intervals
        ]
    )

    website_time = total_interval_seconds(
        merged_website_intervals
    )

    # ========================================================
    # ACTUAL TRACKED TIME
    #
    # IMPORTANT:
    #
    # App + Website are NOT added.
    #
    # Their union is calculated.
    #
    # Example:
    #
    # Chrome       10:00 - 11:00
    # ChatGPT      10:20 - 10:50
    #
    # Actual tracked time = 1 hour
    #
    # NOT 1h30m.
    # ========================================================

    all_usage_intervals = (
        merged_app_intervals
        +
        merged_website_intervals
    )

    merged_usage_intervals = merge_intervals(
        all_usage_intervals
    )

    tracked_seconds = total_interval_seconds(
        merged_usage_intervals
    )

    # ========================================================
    # IDLE TIME
    # ========================================================

    merged_idle_intervals = get_idle_intervals(
        employee_id,
        day_start,
        day_end,
        db
    )

    idle_time = total_interval_seconds(
        merged_idle_intervals
    )

    # ========================================================
    # ACTIVE TIME
    #
    # Remove idle time from actual tracked time.
    # ========================================================

    active_usage_intervals = subtract_intervals(
        merged_usage_intervals,
        merged_idle_intervals
    )

    active_time = total_interval_seconds(
        active_usage_intervals
    )

    # ========================================================
    # CATEGORY TIMELINE
    # ========================================================

    category_timeline = build_category_timeline(
        app_intervals,
        website_intervals
    )

    productive_intervals = (
        category_timeline["productive"]
    )

    non_productive_intervals = (
        category_timeline["non_productive"]
    )

    neutral_intervals = (
        category_timeline["neutral"]
    )

    # ========================================================
    # REMOVE IDLE FROM CATEGORY TIME
    # ========================================================

    productive_intervals = subtract_intervals(
        productive_intervals,
        merged_idle_intervals
    )

    non_productive_intervals = subtract_intervals(
        non_productive_intervals,
        merged_idle_intervals
    )

    neutral_intervals = subtract_intervals(
        neutral_intervals,
        merged_idle_intervals
    )

    # ========================================================
    # FINAL CATEGORY TIMES
    # ========================================================

    productive_time = total_interval_seconds(
        productive_intervals
    )

    non_productive_time = total_interval_seconds(
        non_productive_intervals
    )

    neutral_time = total_interval_seconds(
        neutral_intervals
    )

    # ========================================================
    # SAFETY CHECK
    #
    # Category totals must never exceed active time.
    # ========================================================

    category_total = (
        productive_time
        +
        non_productive_time
        +
        neutral_time
    )

    if category_total > active_time:

        excess = (
            category_total
            - active_time
        )

        # Reduce neutral first because it is
        # the least important category.
        neutral_time = max(
            0,
            neutral_time - excess
        )

    # ========================================================
    # PRODUCTIVE TIME SCORE
    # ========================================================

    if active_time > 0:

        time_score = (
            productive_time
            /
            active_time
        ) * 100

    else:

        time_score = 0

    time_score = max(
        0,
        min(
            100,
            time_score
        )
    )

    # ========================================================
    # KEYBOARD SCORE
    # ========================================================

    KEYSTROKE_TARGET = 10000

    keyboard_score = min(
        float(keystrokes)
        /
        KEYSTROKE_TARGET,
        1
    ) * 100

    # ========================================================
    # MOUSE SCORE
    # ========================================================

    MOUSE_TARGET = 100000

    mouse_score = min(
        float(mouse_events)
        /
        MOUSE_TARGET,
        1
    ) * 100

    # ========================================================
    # ACTIVITY SCORE
    # ========================================================

    activity_score = (
        keyboard_score * 0.5
        +
        mouse_score * 0.5
    )

    # ========================================================
    # FINAL PRODUCTIVITY
    #
    # 70% productive time
    # 30% keyboard/mouse activity
    # ========================================================

    productivity = round(
        (
            time_score * 0.70
        )
        +
        (
            activity_score * 0.30
        )
    )

    productivity = max(
        0,
        min(
            100,
            productivity
        )
    )

    # ========================================================
    # CLEAN APPLICATION TOTALS
    #
    # Same application records are merged.
    # Overlapping durations are NOT added twice.
    # ========================================================

    application_groups = {}

    for item in applications:

        name = (
            item["application"]
            or "Unknown"
        )

        if name not in application_groups:

            application_groups[name] = {
                "application":
                    name,

                "intervals":
                    [],

                "category":
                    item["category"]
            }

        application_groups[name][
            "intervals"
        ].append({

            "start":
                item["start"],

            "end":
                item["end"]
        })

    cleaned_applications = []

    for name, group in application_groups.items():

        merged = merge_intervals(
            group["intervals"]
        )

        duration = total_interval_seconds(
            merged
        )

        cleaned_applications.append({

            "application":
                name,

            "duration":
                duration,

            "category":
                group["category"]
        })

    cleaned_applications.sort(
        key=lambda x: x["duration"],
        reverse=True
    )

    # ========================================================
    # CLEAN WEBSITE TOTALS
    #
    # Same website records are merged.
    # Overlapping durations are NOT added twice.
    # ========================================================

    website_groups = {}

    for item in websites:

        name = (
            item["website"]
            or "Unknown"
        )

        if name not in website_groups:

            website_groups[name] = {
                "website":
                    name,

                "intervals":
                    [],

                "category":
                    item["category"]
            }

        website_groups[name][
            "intervals"
        ].append({

            "start":
                item["start"],

            "end":
                item["end"]
        })

    cleaned_websites = []

    for name, group in website_groups.items():

        merged = merge_intervals(
            group["intervals"]
        )

        duration = total_interval_seconds(
            merged
        )

        cleaned_websites.append({

            "website":
                name,

            "duration":
                duration,

            "category":
                group["category"]
        })

    cleaned_websites.sort(
        key=lambda x: x["duration"],
        reverse=True
    )

    # ========================================================
    # RESPONSE
    # ========================================================

    return {

        "employee_id":
            employee.id,

        "employee_name":
            employee.name,

        "email":
            employee.email,

        "department":
            employee.department,

        "designation":
            employee.designation,

        "selected_date":
            str(selected_date),

        "current_status":
            current_status,

        "active_logs":
            active_logs,

        "idle_logs":
            idle_logs,

        "app_time_seconds":
            app_time,

        "website_time_seconds":
            website_time,

        "tracked_seconds":
            tracked_seconds,

        "active_seconds":
            active_time,

        "idle_seconds":
            idle_time,

        "productive_seconds":
            productive_time,

        "non_productive_seconds":
            non_productive_time,

        "neutral_seconds":
            neutral_time,

        "keystrokes":
            keystrokes,

        "mouse_events":
            mouse_events,

        "keyboard_score":
            round(keyboard_score),

        "mouse_score":
            round(mouse_score),

        "activity_score":
            round(activity_score),

        "time_score":
            round(time_score),

        "productivity":
            productivity,

        "applications":
            cleaned_applications,

        "websites":
            cleaned_websites
    }


# ============================================================
# PRODUCTIVITY SUMMARY
# ============================================================

@router.get("/")
def productivity_summary(
    selected_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):

    selected_date = get_selected_date(
        selected_date
    )

    employees = (
        db.query(Employee)
        .all()
    )

    result = []

    for employee in employees:

        employee_data = (
            calculate_employee_productivity(
                employee.id,
                selected_date,
                db
            )
        )

        result.append({

            "employee_id":
                employee_data["employee_id"],

            "employee_name":
                employee_data["employee_name"],

            "active_logs":
                employee_data["active_logs"],

            "idle_logs":
                employee_data["idle_logs"],

            "app_time_seconds":
                employee_data["app_time_seconds"],

            "website_time_seconds":
                employee_data["website_time_seconds"],

            "tracked_seconds":
                employee_data["tracked_seconds"],

            "active_seconds":
                employee_data["active_seconds"],

            "idle_seconds":
                employee_data["idle_seconds"],

            "productive_seconds":
                employee_data["productive_seconds"],

            "non_productive_seconds":
                employee_data["non_productive_seconds"],

            "neutral_seconds":
                employee_data["neutral_seconds"],

            "productivity":
                employee_data["productivity"],

            "current_status":
                employee_data["current_status"],

            "keystrokes":
                employee_data["keystrokes"],

            "mouse_events":
                employee_data["mouse_events"],

            "time_score":
                employee_data["time_score"]
        })

    return {

        "selected_date":
            str(selected_date),

        "total_employees":
            len(employees),

        "data":
            result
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

    selected_date = get_selected_date(
        selected_date
    )

    return calculate_employee_productivity(
        employee_id,
        selected_date,
        db
    )


# ============================================================
# EMPLOYEE APPLICATIONS
# ============================================================

@router.get("/employee/{employee_id}/applications")
def employee_applications(
    employee_id: int,
    selected_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):

    selected_date = get_selected_date(
        selected_date
    )

    get_employee(
        employee_id,
        db
    )

    day_start, day_end = get_date_range(
        selected_date
    )

    app_rows = get_app_rows_for_day(
        employee_id,
        day_start,
        day_end,
        db
    )

    groups = {}

    for app, interval in app_rows:

        name = (
            app.application_name
            or "Unknown"
        )

        if name not in groups:

            groups[name] = {
                "application":
                    name,

                "intervals":
                    [],

                "category":
                    get_application_category(
                        name,
                        db
                    )
            }

        groups[name][
            "intervals"
        ].append({

            "start":
                interval["start"],

            "end":
                interval["end"]
        })

    result = []

    for name, group in groups.items():

        merged = merge_intervals(
            group["intervals"]
        )

        result.append({

            "application":
                name,

            "duration":
                total_interval_seconds(
                    merged
                ),

            "category":
                group["category"]
        })

    result.sort(
        key=lambda x: x["duration"],
        reverse=True
    )

    return {

        "employee_id":
            employee_id,

        "selected_date":
            str(selected_date),

        "applications":
            result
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

    selected_date = get_selected_date(
        selected_date
    )

    get_employee(
        employee_id,
        db
    )

    day_start, day_end = get_date_range(
        selected_date
    )

    website_rows = get_website_rows_for_day(
        employee_id,
        day_start,
        day_end,
        db
    )

    groups = {}

    for website, interval in website_rows:

        name = (
            website.website
            or "Unknown"
        )

        if name not in groups:

            groups[name] = {
                "website":
                    name,

                "intervals":
                    [],

                "category":
                    get_website_category(
                        name,
                        db
                    )
            }

        groups[name][
            "intervals"
        ].append({

            "start":
                interval["start"],

            "end":
                interval["end"]
        })

    result = []

    for name, group in groups.items():

        merged = merge_intervals(
            group["intervals"]
        )

        result.append({

            "website":
                name,

            "duration":
                total_interval_seconds(
                    merged
                ),

            "category":
                group["category"]
        })

    result.sort(
        key=lambda x: x["duration"],
        reverse=True
    )

    return {

        "employee_id":
            employee_id,

        "selected_date":
            str(selected_date),

        "websites":
            result
    }