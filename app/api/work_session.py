from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime, timedelta, time, timezone, date
from zoneinfo import ZoneInfo

from app.core.database import get_db
from app.models.work_session import WorkSession
from app.models.attendance import Attendance


router = APIRouter(
    prefix="/work-session",
    tags=["Work Session"]
)


# ============================================================
# SETTINGS
# ============================================================

REQUIRED_WORK_SECONDS = 8 * 60 * 60

BREAK_START = time(13, 0)
BREAK_END = time(14, 0)

PAKISTAN_TZ = ZoneInfo("Asia/Karachi")

# Agent heartbeat is normally every 30 seconds.
# If heartbeat is missing for this long, the session is stale.
SESSION_HEARTBEAT_TIMEOUT_SECONDS = 90


# ============================================================
# MANUAL CHECKOUT REQUEST
# ============================================================

class ManualCheckoutRequest(BaseModel):
    checkout_time: str


# ============================================================
# UTC NOW
# ============================================================

def utc_now():
    """
    Database timestamps are stored as naive UTC.
    """
    return datetime.utcnow()


# ============================================================
# NORMALIZE UTC
# ============================================================

def normalize_utc(dt):
    if dt is None:
        return None

    if dt.tzinfo is not None:
        return (
            dt
            .astimezone(timezone.utc)
            .replace(tzinfo=None)
        )

    return dt


# ============================================================
# UTC -> PAKISTAN
# ============================================================

def to_pakistan_time(dt):
    if dt is None:
        return None

    dt = normalize_utc(dt)

    return dt.replace(
        tzinfo=timezone.utc
    ).astimezone(
        PAKISTAN_TZ
    )


# ============================================================
# PAKISTAN LOCAL -> UTC
# ============================================================

def pakistan_to_utc(dt):
    if dt is None:
        return None

    if dt.tzinfo is None:
        dt = dt.replace(
            tzinfo=PAKISTAN_TZ
        )

    return (
        dt
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )


# ============================================================
# FORMAT TIME
# ============================================================

def format_time(total_seconds):
    total_seconds = max(
        int(total_seconds or 0),
        0
    )

    hours = total_seconds // 3600

    minutes = (
        total_seconds % 3600
    ) // 60

    return f"{hours}h {minutes:02d}m"


# ============================================================
# CALCULATE LUNCH BREAK
# ============================================================

def calculate_lunch_break(
    start_utc,
    end_utc
):
    """
    Only 1 PM - 2 PM Pakistan time is treated as lunch.

    Idle time is NOT subtracted from working time here.
    """

    if not start_utc or not end_utc:
        return 0

    start_utc = normalize_utc(
        start_utc
    )

    end_utc = normalize_utc(
        end_utc
    )

    if end_utc <= start_utc:
        return 0

    start_local = to_pakistan_time(
        start_utc
    )

    end_local = to_pakistan_time(
        end_utc
    )

    total_break = 0

    current_date = start_local.date()

    while current_date <= end_local.date():

        break_start_local = datetime.combine(
            current_date,
            BREAK_START,
            tzinfo=PAKISTAN_TZ
        )

        break_end_local = datetime.combine(
            current_date,
            BREAK_END,
            tzinfo=PAKISTAN_TZ
        )

        break_start_utc = pakistan_to_utc(
            break_start_local
        )

        break_end_utc = pakistan_to_utc(
            break_end_local
        )

        overlap_start = max(
            start_utc,
            break_start_utc
        )

        overlap_end = min(
            end_utc,
            break_end_utc
        )

        if overlap_end > overlap_start:

            total_break += int(
                (
                    overlap_end -
                    overlap_start
                ).total_seconds()
            )

        current_date += timedelta(
            days=1
        )

    return max(
        total_break,
        0
    )


# ============================================================
# UPDATE RUNNING SESSION
# ============================================================

def update_running_session(
    employee_id: int,
    heartbeat_time: datetime,
    db: Session
):

    session = (
        db.query(WorkSession)
        .filter(
            WorkSession.employee_id == employee_id,
            WorkSession.status == "Running"
        )
        .order_by(
            WorkSession.id.desc()
        )
        .first()
    )

    if not session:
        return None

    heartbeat_time = normalize_utc(
        heartbeat_time
    )

    session.start_time = normalize_utc(
        session.start_time
    )

    if heartbeat_time < session.start_time:
        heartbeat_time = session.start_time

    elapsed = int(
        (
            heartbeat_time -
            session.start_time
        ).total_seconds()
    )

    elapsed = max(
        elapsed,
        0
    )

    lunch_seconds = calculate_lunch_break(
        session.start_time,
        heartbeat_time
    )

    working_seconds = max(
        elapsed - lunch_seconds,
        0
    )

    regular_seconds = min(
        working_seconds,
        REQUIRED_WORK_SECONDS
    )

    overtime_seconds = max(
        working_seconds -
        REQUIRED_WORK_SECONDS,
        0
    )

    session.working_seconds = int(
        regular_seconds
    )

    session.break_seconds = int(
        lunch_seconds
    )

    session.overtime_seconds = int(
        overtime_seconds
    )

    session.working_hours = format_time(
        regular_seconds
    )

    session.overtime = format_time(
        overtime_seconds
    )

    session.last_heartbeat = heartbeat_time

    db.flush()

    return session


# ============================================================
# CLOSE STALE RUNNING SESSION
# ============================================================

def close_stale_running_session(
    employee_id: int,
    db: Session
):
    """
    Close a running work session when its last heartbeat
    is older than SESSION_HEARTBEAT_TIMEOUT_SECONDS.

    This function should be called from the agent heartbeat
    processing flow as well.
    """

    session = (
        db.query(WorkSession)
        .filter(
            WorkSession.employee_id == employee_id,
            WorkSession.status == "Running"
        )
        .order_by(
            WorkSession.id.desc()
        )
        .first()
    )

    if not session:
        return None

    now = utc_now()

    last_heartbeat = normalize_utc(
        session.last_heartbeat
    )

    if not last_heartbeat:
        last_heartbeat = normalize_utc(
            session.start_time
        )

    heartbeat_age = (
        now - last_heartbeat
    ).total_seconds()

    if heartbeat_age <= SESSION_HEARTBEAT_TIMEOUT_SECONDS:
        return session

    # --------------------------------------------------------
    # Use last successful heartbeat as actual last work time.
    # --------------------------------------------------------

    final_time = last_heartbeat

    update_running_session(
        employee_id=employee_id,
        heartbeat_time=final_time,
        db=db
    )

    session.end_time = final_time

    session.status = "Completed"

    session.last_heartbeat = final_time

    # --------------------------------------------------------
    # Update attendance
    # --------------------------------------------------------

    local_end = to_pakistan_time(
        final_time
    )

    attendance = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == employee_id,
            Attendance.date == local_end.date()
        )
        .order_by(
            Attendance.id.desc()
        )
        .first()
    )

    if attendance:

        attendance.check_out = (
            local_end.time()
        )

        attendance.working_hours = (
            session.working_hours
        )

    db.flush()

    return session


# ============================================================
# CLOSE ALL STALE SESSIONS
# ============================================================

def close_all_stale_sessions(
    db: Session
):
    """
    Check all running sessions and close sessions whose
    heartbeat has timed out.
    """

    sessions = (
        db.query(WorkSession)
        .filter(
            WorkSession.status == "Running"
        )
        .all()
    )

    closed_sessions = []

    for session in sessions:

        result = close_stale_running_session(
            employee_id=session.employee_id,
            db=db
        )

        if (
            result
            and result.status == "Completed"
        ):

            closed_sessions.append(
                result
            )

    if closed_sessions:
        db.commit()

    return closed_sessions


# ============================================================
# CHECK TODAY'S COMPLETED SESSION
# ============================================================

def get_today_completed_session(
    employee_id: int,
    db: Session
):

    now_local = to_pakistan_time(
        utc_now()
    )

    sessions = (
        db.query(WorkSession)
        .filter(
            WorkSession.employee_id == employee_id
        )
        .order_by(
            WorkSession.id.desc()
        )
        .all()
    )

    for session in sessions:

        if session.start_time is None:
            continue

        session_local = to_pakistan_time(
            session.start_time
        )

        if (
            session_local.date()
            == now_local.date()
            and session.status == "Completed"
        ):

            return session

    return None


# ============================================================
# GET OR CREATE RUNNING SESSION
# ============================================================

def get_or_create_running_session(
    employee_id: int,
    db: Session
):

    # --------------------------------------------------------
    # Existing running session
    # --------------------------------------------------------

    session = (
        db.query(WorkSession)
        .filter(
            WorkSession.employee_id == employee_id,
            WorkSession.status == "Running"
        )
        .order_by(
            WorkSession.id.desc()
        )
        .first()
    )

    if session:

        # If somehow stale, close it.
        stale_result = close_stale_running_session(
            employee_id=employee_id,
            db=db
        )

        if (
            stale_result
            and stale_result.status == "Completed"
        ):

            session = None

        else:

            return session

    # --------------------------------------------------------
    # Do not check in again same day
    # --------------------------------------------------------

    completed_today = get_today_completed_session(
        employee_id,
        db
    )

    if completed_today:

        raise HTTPException(
            status_code=409,
            detail=(
                "Employee already checked out today. "
                "Automatic check-in is disabled until "
                "the next day."
            )
        )

    # --------------------------------------------------------
    # Create new session
    # --------------------------------------------------------

    now = utc_now()

    session = WorkSession(
        employee_id=employee_id,
        start_time=now,
        end_time=None,
        working_seconds=0,
        break_seconds=0,
        overtime_seconds=0,
        working_hours="0h 00m",
        overtime="0h 00m",
        status="Running",
        last_heartbeat=now
    )

    db.add(session)

    db.flush()

    # --------------------------------------------------------
    # Create / Update Attendance
    # --------------------------------------------------------

    local_now = to_pakistan_time(
        now
    )

    attendance = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == employee_id,
            Attendance.date == local_now.date()
        )
        .order_by(
            Attendance.id.desc()
        )
        .first()
    )

    if not attendance:

        attendance = Attendance(
            employee_id=employee_id,
            date=local_now.date(),
            check_in=local_now.time(),
            check_out=None,
            working_hours="0h 00m",
            status="Present"
        )

        db.add(attendance)

    else:

        if not attendance.check_in:

            attendance.check_in = (
                local_now.time()
            )

        attendance.check_out = None

        attendance.status = "Present"

    db.flush()

    return session


# ============================================================
# SESSION RESPONSE
# ============================================================

def session_response(session):
    """
    Standard response used by work-session endpoints.
    All displayed times are Pakistan time.
    """

    start_local = to_pakistan_time(
        session.start_time
    )

    end_local = (
        to_pakistan_time(
            session.end_time
        )
        if session.end_time
        else None
    )

    heartbeat_local = (
        to_pakistan_time(
            session.last_heartbeat
        )
        if session.last_heartbeat
        else None
    )

    return {

        "id": session.id,

        "session_id": session.id,

        "employee_id": session.employee_id,

        "date": (
            start_local.date().isoformat()
            if start_local
            else None
        ),

        "start_date": (
            start_local.date().isoformat()
            if start_local
            else None
        ),

        "start_time": start_local,

        "end_date": (
            end_local.date().isoformat()
            if end_local
            else None
        ),

        "end_time": end_local,

        "working_seconds": (
            session.working_seconds or 0
        ),

        "working_hours": (
            session.working_hours
            or "0h 00m"
        ),

        "break_seconds": (
            session.break_seconds or 0
        ),

        "break_hours": format_time(
            session.break_seconds or 0
        ),

        "overtime_seconds": (
            session.overtime_seconds or 0
        ),

        "overtime": (
            session.overtime
            or "0h 00m"
        ),

        "last_heartbeat": heartbeat_local,

        "status": session.status
    }


# ============================================================
# AUTOMATIC CHECK-IN
# ============================================================

@router.post("/automatic-check-in/{employee_id}")
def automatic_check_in(
    employee_id: int,
    agent_key: str = Query(None),
    db: Session = Depends(get_db)
):

    try:

        session = get_or_create_running_session(
            employee_id=employee_id,
            db=db
        )

        db.commit()

        db.refresh(session)

        return {
            "message": "Automatic Check-In successful",
            **session_response(session)
        }

    except HTTPException:
        raise


# ============================================================
# START WORK SESSION
# ============================================================

@router.post(
    "/start/{employee_id}"
)
def start_work_session(
    employee_id: int,
    db: Session = Depends(get_db)
):

    try:

        session = get_or_create_running_session(
            employee_id=employee_id,
            db=db
        )

        db.commit()

        db.refresh(session)

        return {
            "message": "Work session started",
            **session_response(session)
        }

    except HTTPException:
        raise


# ============================================================
# STOP WORK SESSION - CURRENT TIME
# ============================================================

@router.post(
    "/stop/{employee_id}"
)
def stop_work_session(
    employee_id: int,
    db: Session = Depends(get_db)
):

    now = utc_now()

    session = (
        db.query(WorkSession)
        .filter(
            WorkSession.employee_id == employee_id,
            WorkSession.status == "Running"
        )
        .order_by(
            WorkSession.id.desc()
        )
        .first()
    )

    if not session:

        raise HTTPException(
            status_code=404,
            detail="No running work session found"
        )

    update_running_session(
        employee_id=employee_id,
        heartbeat_time=now,
        db=db
    )

    session.end_time = now

    session.status = "Completed"

    session.last_heartbeat = now

    local_now = to_pakistan_time(
        now
    )

    attendance = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == employee_id,
            Attendance.date == local_now.date()
        )
        .order_by(
            Attendance.id.desc()
        )
        .first()
    )

    if attendance:

        attendance.check_out = (
            local_now.time()
        )

        attendance.working_hours = (
            session.working_hours
        )

        if (
            session.working_seconds
            >= REQUIRED_WORK_SECONDS
        ):

            attendance.status = "Present"

    db.commit()

    db.refresh(session)

    return {
        "message": "Work session stopped",
        **session_response(session)
    }


# ============================================================
# MANUAL CHECKOUT
# ============================================================

@router.post(
    "/manual-checkout/{employee_id}"
)
def manual_checkout(
    employee_id: int,
    payload: ManualCheckoutRequest,
    db: Session = Depends(get_db)
):

    # --------------------------------------------------------
    # Find running session
    # --------------------------------------------------------

    session = (
        db.query(WorkSession)
        .filter(
            WorkSession.employee_id == employee_id,
            WorkSession.status == "Running"
        )
        .order_by(
            WorkSession.id.desc()
        )
        .first()
    )

    if not session:

        raise HTTPException(
            status_code=404,
            detail="No running work session found"
        )

    # --------------------------------------------------------
    # Parse Pakistan checkout time
    # --------------------------------------------------------

    try:

        checkout_value = (
            payload.checkout_time.strip()
        )

        if len(checkout_value) == 5:

            checkout_value += ":00"

        checkout_local_time = datetime.strptime(
            checkout_value,
            "%H:%M:%S"
        ).time()

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid checkout time. "
                "Use HH:MM or HH:MM:SS."
            )
        )

    # --------------------------------------------------------
    # Today's Pakistan date
    # --------------------------------------------------------

    today_local = to_pakistan_time(
        utc_now()
    )

    checkout_local = datetime.combine(
        today_local.date(),
        checkout_local_time,
        tzinfo=PAKISTAN_TZ
    )

    checkout_utc = pakistan_to_utc(
        checkout_local
    )

    session_start = normalize_utc(
        session.start_time
    )

    # --------------------------------------------------------
    # Validate checkout
    # --------------------------------------------------------

    if checkout_utc < session_start:

        raise HTTPException(
            status_code=400,
            detail=(
                "Checkout time cannot be earlier "
                "than check-in time."
            )
        )

    # --------------------------------------------------------
    # Calculate final working time
    # --------------------------------------------------------

    elapsed = int(
        (
            checkout_utc -
            session_start
        ).total_seconds()
    )

    lunch_seconds = calculate_lunch_break(
        session_start,
        checkout_utc
    )

    working_seconds = max(
        elapsed - lunch_seconds,
        0
    )

    regular_seconds = min(
        working_seconds,
        REQUIRED_WORK_SECONDS
    )

    overtime_seconds = max(
        working_seconds -
        REQUIRED_WORK_SECONDS,
        0
    )

    # --------------------------------------------------------
    # Complete session
    # --------------------------------------------------------

    session.end_time = checkout_utc

    session.last_heartbeat = checkout_utc

    session.working_seconds = int(
        regular_seconds
    )

    session.break_seconds = int(
        lunch_seconds
    )

    session.overtime_seconds = int(
        overtime_seconds
    )

    session.working_hours = format_time(
        regular_seconds
    )

    session.overtime = format_time(
        overtime_seconds
    )

    session.status = "Completed"

    # --------------------------------------------------------
    # Update attendance
    # --------------------------------------------------------

    attendance = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == employee_id,
            Attendance.date == today_local.date()
        )
        .order_by(
            Attendance.id.desc()
        )
        .first()
    )

    if attendance:

        attendance.check_out = (
            checkout_local_time
        )

        attendance.working_hours = (
            session.working_hours
        )

        if (
            session.working_seconds
            >= REQUIRED_WORK_SECONDS
        ):

            attendance.status = "Present"

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    db.commit()

    db.refresh(session)

    return {
        "message": "Manual Check-Out successful",
        **session_response(session)
    }


# ============================================================
# GET CURRENT RUNNING SESSION
# ============================================================

@router.get(
    "/running/{employee_id}"
)
def get_running_session(
    employee_id: int,
    db: Session = Depends(get_db)
):

    # --------------------------------------------------------
    # Check stale session first
    # --------------------------------------------------------

    stale_session = close_stale_running_session(
        employee_id=employee_id,
        db=db
    )

    if (
        stale_session
        and stale_session.status == "Completed"
    ):

        db.commit()

        return {
            "message": "Work session timed out",
            **session_response(stale_session)
        }

    # --------------------------------------------------------
    # Find running session
    # --------------------------------------------------------

    session = (
        db.query(WorkSession)
        .filter(
            WorkSession.employee_id == employee_id,
            WorkSession.status == "Running"
        )
        .order_by(
            WorkSession.id.desc()
        )
        .first()
    )

    if not session:

        return {
            "message": "No running work session",
            "employee_id": employee_id,
            "date": (
                get_today_pakistan_date()
                .isoformat()
            ),
            "status": "Stopped"
        }

    # --------------------------------------------------------
    # Update calculation using current server time
    # --------------------------------------------------------

    now = utc_now()

    update_running_session(
        employee_id=employee_id,
        heartbeat_time=now,
        db=db
    )

    db.commit()

    db.refresh(session)

    return session_response(session)


# ============================================================
# GET TODAY'S PAKISTAN DATE
# ============================================================

def get_today_pakistan_date():
    return datetime.now(
        PAKISTAN_TZ
    ).date()


# ============================================================
# GET EMPLOYEE WORK SESSIONS
# ============================================================

@router.get(
    "/employee/{employee_id}"
)
def get_employee_work_sessions(
    employee_id: int,
    selected_date: date = None,
    db: Session = Depends(get_db)
):

    # --------------------------------------------------------
    # Close stale session first
    # --------------------------------------------------------

    close_stale_running_session(
        employee_id=employee_id,
        db=db
    )

    # --------------------------------------------------------
    # Build query
    # --------------------------------------------------------

    query = (
        db.query(WorkSession)
        .filter(
            WorkSession.employee_id == employee_id
        )
    )

    # --------------------------------------------------------
    # Optional date filter
    # --------------------------------------------------------

    sessions = (
        query
        .order_by(
            WorkSession.id.desc()
        )
        .all()
    )

    result = []

    for session in sessions:

        start_local = to_pakistan_time(
            session.start_time
        )

        if not start_local:
            continue

        # ----------------------------------------------------
        # Date filtering in Pakistan time
        # ----------------------------------------------------

        if (
            selected_date
            and start_local.date()
            != selected_date
        ):

            continue

        result.append(
            session_response(session)
        )

    db.commit()

    return result