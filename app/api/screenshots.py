from typing import Optional
import os
import shutil
from uuid import uuid4
from datetime import datetime, timezone, date, time
from zoneinfo import ZoneInfo

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
    Query
)

from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.screenshot import Screenshot
from app.models.employee import Employee
from app.models.agent import Agent


router = APIRouter(
    prefix="/screenshots",
    tags=["Screenshots"]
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
    Current UTC time.
    Database timestamps are stored as UTC.
    """
    return datetime.now(timezone.utc)


# ============================================================
# NORMALIZE UTC
# ============================================================

def normalize_utc(dt):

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
# PAKISTAN DATE -> UTC RANGE
# ============================================================

def get_utc_date_range(selected_date: date):
    """
    Convert a Pakistan calendar date into UTC start/end range.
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
# UPLOAD SCREENSHOT
# ============================================================

@router.post("/upload")
def upload_screenshot(

    agent_key: str = Form(...),

    image: UploadFile = File(...),

    db: Session = Depends(get_db)

):

    # --------------------------------------------------------
    # FIND AGENT
    # --------------------------------------------------------

    agent = (
        db.query(Agent)
        .filter(
            Agent.agent_key == agent_key
        )
        .first()
    )

    if not agent:

        raise HTTPException(
            status_code=404,
            detail="Invalid Agent Key"
        )

    employee_id = agent.employee_id

    # --------------------------------------------------------
    # CREATE DIRECTORY
    # --------------------------------------------------------

    os.makedirs(
        "uploads/screenshots",
        exist_ok=True
    )

    # --------------------------------------------------------
    # FILE EXTENSION
    # --------------------------------------------------------

    original_filename = (
        image.filename
        or "screenshot.png"
    )

    extension = os.path.splitext(
        original_filename
    )[1]

    if not extension:
        extension = ".png"

    # --------------------------------------------------------
    # UNIQUE FILE NAME
    # --------------------------------------------------------

    filename = (
        f"{uuid4()}{extension}"
    )

    filepath = os.path.join(
        "uploads",
        "screenshots",
        filename
    )

    # --------------------------------------------------------
    # SAVE IMAGE
    # --------------------------------------------------------

    try:

        with open(
            filepath,
            "wb"
        ) as buffer:

            shutil.copyfileobj(
                image.file,
                buffer
            )

    finally:

        image.file.close()

    # --------------------------------------------------------
    # DATABASE RECORD
    # --------------------------------------------------------

    new_screenshot = Screenshot(

        employee_id=employee_id,

        image_path=filepath

    )

    db.add(new_screenshot)

    db.commit()

    db.refresh(
        new_screenshot
    )

    captured_at = to_pakistan_time(
        new_screenshot.captured_at
    )

    return {

        "message": (
            "Screenshot uploaded successfully"
        ),

        "id": new_screenshot.id,

        "employee_id": employee_id,

        "image_path": filepath,

        "captured_at": captured_at,

        "date": (
            captured_at.date().isoformat()
            if captured_at
            else None
        )

    }


# ============================================================
# GET EMPLOYEE SCREENSHOTS
# ============================================================

@router.get("/employee/{employee_id}")
def get_employee_screenshots(

    employee_id: int,

    selected_date: Optional[date] = Query(
        None,
        description="Pakistan date in YYYY-MM-DD format"
    ),

    db: Session = Depends(get_db)

):

    query = (
        db.query(Screenshot)
        .filter(
            Screenshot.employee_id == employee_id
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

            Screenshot.captured_at >= start_utc,

            Screenshot.captured_at <= end_utc

        )

    # --------------------------------------------------------
    # GET SCREENSHOTS
    # --------------------------------------------------------

    screenshots = (
        query
        .order_by(
            Screenshot.captured_at.desc()
        )
        .all()
    )

    # --------------------------------------------------------
    # EMPLOYEE
    # --------------------------------------------------------

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    result = []

    for shot in screenshots:

        captured_at = to_pakistan_time(
            shot.captured_at
        )

        result.append({

            "id": shot.id,

            "employee_id": shot.employee_id,

            "image_path": shot.image_path,

            "captured_at": captured_at,

            "date": (
                captured_at.date().isoformat()
                if captured_at
                else None
            ),

            "employee": {

                "id": employee.id,

                "name": employee.name,

                "email": employee.email,

                "department": employee.department,

                "designation": employee.designation,

                "status": employee.status

            } if employee else None

        })

    return result


# ============================================================
# GET ALL SCREENSHOTS
# ============================================================

@router.get("/")
def get_screenshots(

    employee_id: Optional[int] = Query(
        None
    ),

    selected_date: Optional[date] = Query(
        None,
        description="Pakistan date in YYYY-MM-DD format"
    ),

    db: Session = Depends(get_db)

):

    query = db.query(
        Screenshot
    )

    # --------------------------------------------------------
    # EMPLOYEE FILTER
    # --------------------------------------------------------

    if employee_id is not None:

        query = query.filter(

            Screenshot.employee_id == employee_id

        )

    # --------------------------------------------------------
    # DATE FILTER
    # --------------------------------------------------------

    if selected_date:

        start_utc, end_utc = get_utc_date_range(
            selected_date
        )

        query = query.filter(

            Screenshot.captured_at >= start_utc,

            Screenshot.captured_at <= end_utc

        )

    # --------------------------------------------------------
    # GET SCREENSHOTS
    # --------------------------------------------------------

    screenshots = (
        query
        .order_by(
            Screenshot.captured_at.desc()
        )
        .limit(500)
        .all()
    )

    result = []

    for shot in screenshots:

        employee = (
            db.query(Employee)
            .filter(
                Employee.id == shot.employee_id
            )
            .first()
        )

        captured_at = to_pakistan_time(
            shot.captured_at
        )

        result.append({

            "id": shot.id,

            "employee_id": shot.employee_id,

            "image_path": shot.image_path,

            "captured_at": captured_at,

            "date": (
                captured_at.date().isoformat()
                if captured_at
                else None
            ),

            "employee": {

                "id": employee.id,

                "name": employee.name,

                "email": employee.email,

                "department": employee.department,

                "designation": employee.designation,

                "status": employee.status

            } if employee else None

        })

    return result


# ============================================================
# DELETE SCREENSHOT
# ============================================================

@router.delete("/{screenshot_id}")
def delete_screenshot(

    screenshot_id: int,

    db: Session = Depends(get_db)

):

    screenshot = (
        db.query(Screenshot)
        .filter(
            Screenshot.id == screenshot_id
        )
        .first()
    )

    if not screenshot:

        raise HTTPException(

            status_code=404,

            detail="Screenshot not found"

        )

    # --------------------------------------------------------
    # DELETE IMAGE FILE
    # --------------------------------------------------------

    if screenshot.image_path:

        if os.path.exists(
            screenshot.image_path
        ):

            try:

                os.remove(
                    screenshot.image_path
                )

            except OSError as e:

                raise HTTPException(
                    status_code=500,
                    detail=(
                        f"Could not delete screenshot file: {e}"
                    )
                )

    # --------------------------------------------------------
    # DELETE DATABASE RECORD
    # --------------------------------------------------------

    db.delete(
        screenshot
    )

    db.commit()

    return {

        "message": (
            "Screenshot deleted successfully"
        )

    }