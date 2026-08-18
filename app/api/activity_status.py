from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from datetime import datetime, timezone, timedelta, date
from zoneinfo import ZoneInfo

from app.core.database import get_db

from app.models.activity_status import ActivityStatus
from app.models.daily_activity import DailyActivity
from app.models.agent import Agent
from app.models.employee import Employee

from app.schemas.activity_status import ActivityStatusCreate


router = APIRouter(
    prefix="/activity-status",
    tags=["Activity Status"]
)


# ============================================================
# SETTINGS
# ============================================================

PAKISTAN_TZ = ZoneInfo("Asia/Karachi")

# Agent heartbeat is normally every 30 seconds.
# After 90 seconds without heartbeat => Offline.
HEARTBEAT_TIMEOUT_SECONDS = 90

# 60 seconds without keyboard/click/scroll => Idle.
IDLE_THRESHOLD_SECONDS = 60


# ============================================================
# UTC NOW
# ============================================================

def utc_now():
    """
    Return current UTC time as timezone-aware datetime.
    """

    return datetime.now(timezone.utc)


# ============================================================
# NORMALIZE UTC
# ============================================================

def normalize_utc(dt):
    """
    Convert database datetime to timezone-aware UTC.

    Handles both:
    - naive UTC datetime
    - timezone-aware datetime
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
# PAKISTAN DATE
# ============================================================

def get_today():
    """
    Return today's date according to Pakistan time.
    """

    return datetime.now(
        PAKISTAN_TZ
    ).date()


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
# MARK STALE EMPLOYEES OFFLINE
# ============================================================

def mark_stale_employees_offline(
    db: Session
):
    """
    Mark employees Offline when their agent has not
    sent a heartbeat for HEARTBEAT_TIMEOUT_SECONDS.
    """

    now = utc_now()

    cutoff_time = (
        now -
        timedelta(
            seconds=HEARTBEAT_TIMEOUT_SECONDS
        )
    )

    agents_list = (
        db.query(Agent)
        .filter(
            Agent.last_seen.isnot(None)
        )
        .all()
    )

    changed = False

    for agent in agents_list:

        if not agent.last_seen:
            continue

        last_seen = normalize_utc(
            agent.last_seen
        )

        # ----------------------------------------------------
        # Agent is still online
        # ----------------------------------------------------

        if last_seen >= cutoff_time:

            continue

        # ----------------------------------------------------
        # Agent is stale
        # ----------------------------------------------------

        if agent.status != "Offline":

            agent.status = "Offline"

            changed = True

        employee_id = agent.employee_id

        if not employee_id:
            continue

        # ----------------------------------------------------
        # Activity Status
        # ----------------------------------------------------

        record = (
            db.query(ActivityStatus)
            .filter(
                ActivityStatus.employee_id
                == employee_id
            )
            .first()
        )

        if record:

            if record.status != "Offline":

                record.status = "Offline"
                record.updated_at = now

                changed = True

        # ----------------------------------------------------
        # Employee Status
        # ----------------------------------------------------

        employee = (
            db.query(Employee)
            .filter(
                Employee.id == employee_id
            )
            .first()
        )

        if employee:

            if employee.status != "Offline":

                employee.status = "Offline"

                changed = True

    if changed:

        db.commit()


# ============================================================
# GET / CREATE DAILY ACTIVITY
# ============================================================

def get_daily_activity(
    employee_id: int,
    activity_date: date,
    db: Session
):

    daily = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.employee_id
            == employee_id,
            DailyActivity.activity_date
            == activity_date
        )
        .first()
    )

    if not daily:

        daily = DailyActivity(
            employee_id=employee_id,
            activity_date=activity_date,
            keystrokes=0,
            mouse_events=0,
            idle_seconds=0
        )

        db.add(daily)

        db.flush()

    return daily


# ============================================================
# UPDATE ACTIVITY STATUS
# ============================================================

@router.post("/")
def update_activity_status(
    data: ActivityStatusCreate,
    db: Session = Depends(get_db)
):

    # --------------------------------------------------------
    # First mark stale agents Offline
    # --------------------------------------------------------

    mark_stale_employees_offline(
        db
    )

    # --------------------------------------------------------
    # Find agent
    # --------------------------------------------------------

    agent = (
        db.query(Agent)
        .filter(
            Agent.agent_key
            == data.agent_key
        )
        .first()
    )

    if not agent:

        return {
            "error": "Invalid agent key"
        }

    employee_id = agent.employee_id

    now = utc_now()

    today = get_today()

    # --------------------------------------------------------
    # Update agent
    # --------------------------------------------------------

    agent.status = "Online"

    agent.last_seen = now

    # --------------------------------------------------------
    # Incoming values
    # --------------------------------------------------------

    current_idle = max(
        int(
            data.idle_seconds or 0
        ),
        0
    )

    incoming_keystrokes = max(
        int(
            data.keystrokes or 0
        ),
        0
    )

    incoming_mouse = max(
        int(
            data.mouse_events or 0
        ),
        0
    )

    # ========================================================
    # FIND ACTIVITY STATUS
    # ========================================================

    record = (
        db.query(ActivityStatus)
        .filter(
            ActivityStatus.employee_id
            == employee_id
        )
        .first()
    )

    # ========================================================
    # NEW ACTIVITY STATUS
    # ========================================================

    if not record:

        current_status = (
            "Idle"
            if current_idle >= IDLE_THRESHOLD_SECONDS
            else "Active"
        )

        record = ActivityStatus(
            employee_id=employee_id,
            agent_id=agent.id,
            status=current_status,
            idle_seconds=current_idle,
            total_idle_seconds=current_idle,
            last_idle_seconds=current_idle,
            keystrokes=incoming_keystrokes,
            mouse_events=incoming_mouse,
            last_activity=now,
            updated_at=now,
            last_idle_date=now
        )

        db.add(record)

        previous_idle = 0

    # ========================================================
    # EXISTING ACTIVITY STATUS
    # ========================================================

    else:

        previous_idle = (
            record.idle_seconds or 0
        )

        # ----------------------------------------------------
        # Determine previous Pakistan date
        # ----------------------------------------------------

        last_date = None

        if record.last_idle_date:

            last_idle_date = normalize_utc(
                record.last_idle_date
            )

            last_date = (
                last_idle_date
                .astimezone(PAKISTAN_TZ)
                .date()
            )

        # ----------------------------------------------------
        # New Pakistan day
        # ----------------------------------------------------

        if last_date != today:

            record.total_idle_seconds = 0

            record.last_idle_seconds = 0

            record.idle_seconds = 0

            record.last_idle_date = now

            previous_idle = 0

        # ----------------------------------------------------
        # Calculate NEW idle seconds
        # ----------------------------------------------------

        idle_difference = 0

        if current_idle > previous_idle:

            idle_difference = (
                current_idle -
                previous_idle
            )

            record.total_idle_seconds = (
                record.total_idle_seconds or 0
            ) + idle_difference

        # ----------------------------------------------------
        # Current idle
        # ----------------------------------------------------

        record.idle_seconds = current_idle

        record.last_idle_seconds = current_idle

        # ----------------------------------------------------
        # Status
        # ----------------------------------------------------

        if current_idle >= IDLE_THRESHOLD_SECONDS:

            record.status = "Idle"

        else:

            record.status = "Active"

        # ----------------------------------------------------
        # Agent
        # ----------------------------------------------------

        record.agent_id = agent.id

        # ----------------------------------------------------
        # Counters
        # ----------------------------------------------------

        record.keystrokes = (
            record.keystrokes or 0
        ) + incoming_keystrokes

        record.mouse_events = (
            record.mouse_events or 0
        ) + incoming_mouse

        # ----------------------------------------------------
        # Timestamps
        # ----------------------------------------------------

        record.last_activity = now

        record.updated_at = now

        record.last_idle_date = now

    # ========================================================
    # DAILY ACTIVITY
    # ========================================================

    daily = get_daily_activity(
        employee_id=employee_id,
        activity_date=today,
        db=db
    )

    # --------------------------------------------------------
    # Daily keyboard/mouse counters
    # --------------------------------------------------------

    daily.keystrokes = (
        daily.keystrokes or 0
    ) + incoming_keystrokes

    daily.mouse_events = (
        daily.mouse_events or 0
    ) + incoming_mouse

    # --------------------------------------------------------
    # Daily idle
    # --------------------------------------------------------

    if not record:

        pass

    if (
        'idle_difference' in locals()
        and idle_difference > 0
    ):

        daily.idle_seconds = (
            daily.idle_seconds or 0
        ) + idle_difference

    # For a brand-new record where current idle
    # was already present.
    elif (
        daily.idle_seconds == 0
        and current_idle > 0
        and previous_idle == 0
    ):

        daily.idle_seconds = current_idle

    # ========================================================
    # EMPLOYEE ONLINE
    # ========================================================

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    if employee:

        employee.status = "Online"

    # ========================================================
    # SAVE
    # ========================================================

    db.commit()

    db.refresh(record)

    db.refresh(daily)

    # ========================================================
    # RESPONSE
    # ========================================================

    return {

        "message": "Activity updated",

        "employee_id": employee_id,

        "date": today,

        "status": record.status,

        "idle_seconds": (
            record.idle_seconds or 0
        ),

        "total_idle_seconds": (
            record.total_idle_seconds or 0
        ),

        "daily_idle_seconds": (
            daily.idle_seconds or 0
        ),

        "daily_keystrokes": (
            daily.keystrokes or 0
        ),

        "daily_mouse_events": (
            daily.mouse_events or 0
        ),

        "last_activity": to_pakistan_time(
            record.last_activity
        )
    }


# ============================================================
# GET ACTIVITY STATUS
# ============================================================

@router.get("/")
def get_activity_status(
    selected_date: date = Query(None),
    db: Session = Depends(get_db)
):

    # --------------------------------------------------------
    # Mark stale agents Offline
    # --------------------------------------------------------

    mark_stale_employees_offline(
        db
    )

    # --------------------------------------------------------
    # If no date supplied, use Pakistan today
    # --------------------------------------------------------

    if selected_date is None:

        selected_date = get_today()

    # --------------------------------------------------------
    # Get activity records
    # --------------------------------------------------------

    records = (
        db.query(ActivityStatus)
        .all()
    )

    result = []

    for record in records:

        employee = (
            db.query(Employee)
            .filter(
                Employee.id
                == record.employee_id
            )
            .first()
        )

        # ----------------------------------------------------
        # Find latest agent
        # ----------------------------------------------------

        agent = (
            db.query(Agent)
            .filter(
                Agent.employee_id
                == record.employee_id
            )
            .order_by(
                Agent.id.desc()
            )
            .first()
        )

        # ====================================================
        # SELECTED DATE DATA
        # ====================================================

        daily = (
            db.query(DailyActivity)
            .filter(
                DailyActivity.employee_id
                == record.employee_id,

                DailyActivity.activity_date
                == selected_date
            )
            .first()
        )

        daily_idle_seconds = 0
        daily_keystrokes = 0
        daily_mouse_events = 0

        if daily:

            daily_idle_seconds = (
                daily.idle_seconds or 0
            )

            daily_keystrokes = (
                daily.keystrokes or 0
            )

            daily_mouse_events = (
                daily.mouse_events or 0
            )

        # ====================================================
        # CURRENT LIVE STATUS
        # ====================================================

        current_status = "Offline"

        if agent and agent.last_seen:

            last_seen = normalize_utc(
                agent.last_seen
            )

            now = utc_now()

            difference = (
                now -
                last_seen
            )

            if difference <= timedelta(
                seconds=HEARTBEAT_TIMEOUT_SECONDS
            ):

                current_idle = (
                    record.idle_seconds or 0
                )

                if (
                    current_idle
                    >= IDLE_THRESHOLD_SECONDS
                ):

                    current_status = "Idle"

                else:

                    current_status = "Active"

            else:

                current_status = "Offline"

        # ====================================================
        # RESULT
        # ====================================================

        result.append({

            "employee_id":
                record.employee_id,

            "employee_name":
                (
                    employee.name
                    if employee
                    else None
                ),

            "status":
                current_status,

            "date":
                selected_date,

            # Current live idle
            "idle_seconds":
                record.idle_seconds or 0,

            # Current day's cumulative idle
            "total_idle_seconds":
                (
                    record.total_idle_seconds or 0
                )
                if selected_date == get_today()
                else daily_idle_seconds,

            # Selected date
            "daily_idle_seconds":
                daily_idle_seconds,

            "keystrokes":
                daily_keystrokes,

            "mouse_events":
                daily_mouse_events,

            "last_activity":
                to_pakistan_time(
                    record.last_activity
                ),

            "last_seen":
                (
                    to_pakistan_time(
                        agent.last_seen
                    )
                    if agent
                    and agent.last_seen
                    else None
                )
        })

    return result