from typing import Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db

from app.models.website_usage import WebsiteUsage
from app.models.website_category import WebsiteCategory
from app.models.employee import Employee

from app.schemas.website_usage import WebsiteUsageCreate


router = APIRouter(
    prefix="/website-usage",
    tags=["Website Usage"]
)


@router.post("/")
def create_website_usage(
    data: WebsiteUsageCreate,
    db: Session = Depends(get_db)
):

    category_record = None

    categories = db.query(WebsiteCategory).all()

    for item in categories:
        if item.website in data.website:
            category_record = item
            break


    if category_record:
        category = category_record.category
    else:
        category = "Neutral"


    usage = WebsiteUsage(

        employee_id=data.employee_id,

        website=data.website,

        page_title=data.page_title,

        browser=data.browser,

        category=category,

        start_time=datetime.now(timezone.utc),

        duration=0

    )


    db.add(usage)

    db.commit()

    db.refresh(usage)


    return {

        "message": "Website usage saved",

        "id": usage.id,

        "category": usage.category

    }

# ==========================================
# END WEBSITE USAGE
# ==========================================

@router.post("/end/{usage_id}")
def end_website_usage(

    usage_id: int,

    db: Session = Depends(get_db)

):

    usage = db.query(WebsiteUsage).filter(
        WebsiteUsage.id == usage_id
    ).first()

    if not usage:

        return {

            "error": "Website usage not found"

        }

    end_time = datetime.now(timezone.utc)

    start_time = usage.start_time

    if start_time.tzinfo is None:

        start_time = start_time.replace(
            tzinfo=timezone.utc
        )

    duration = int(
        (end_time - start_time).total_seconds()
    )

    usage.duration = duration

    db.commit()
    db.refresh(usage)

    return {

        "message": "Website usage ended",

        "id": usage.id,

        "duration": usage.duration

    }

    # ==========================================
# GET EMPLOYEE WEBSITE USAGE
# ==========================================

@router.get("/employee/{employee_id}")
def get_employee_website_usage(

    employee_id: int,

    db: Session = Depends(get_db)

):

    usages = db.query(WebsiteUsage).filter(

        WebsiteUsage.employee_id == employee_id

    ).order_by(

        WebsiteUsage.id.desc()

    ).all()


    result = []


    for usage in usages:


        employee = db.query(Employee).filter(

            Employee.id == usage.employee_id

        ).first()


        result.append({

            "id": usage.id,

            "employee_id": usage.employee_id,

            "website": usage.website,

            "page_title": usage.page_title,

            "browser": usage.browser,

            "category": usage.category,

            "duration": usage.duration,

            "start_time": usage.start_time,

            "employee": {

                "name": employee.name

            } if employee else None

        })


    return result



# ==========================================
# GET ALL WEBSITE USAGE
# ==========================================

@router.get("/")
def get_website_usage(

    employee_id: Optional[int] = Query(None),

    db: Session = Depends(get_db)

):

    query = (

        db.query(

            WebsiteUsage,

            Employee.name

        )

        .join(

            Employee,

            WebsiteUsage.employee_id == Employee.id

        )

    )


    if employee_id is not None:

        query = query.filter(

            WebsiteUsage.employee_id == employee_id

        )


    usages = (
        query.order_by(
             WebsiteUsage.start_time.desc()
        )
        .limit(500)
        .all()
    )


    result = []


    for usage, employee_name in usages:


        result.append({

            "id": usage.id,

            "employee_id": usage.employee_id,

            "website": usage.website,

            "page_title": usage.page_title,

            "browser": usage.browser,

            "category": usage.category,

            "duration": usage.duration,

            "start_time": usage.start_time,

            "employee": {

                "name": employee_name

            }

        })


    return result

# ==========================================
# UPDATE LIVE WEBSITE DURATION
# ==========================================

@router.post("/update/{usage_id}")
def update_website_duration(
    usage_id: int,
    db: Session = Depends(get_db)
):

    usage = db.query(WebsiteUsage).filter(
        WebsiteUsage.id == usage_id
    ).first()


    if not usage:

        return {
            "message": "Website usage not found"
        }


    now = datetime.now(timezone.utc)


    start_time = usage.start_time


    if start_time.tzinfo is None:

        start_time = start_time.replace(
            tzinfo=timezone.utc
        )


    usage.duration = int(
        (now - start_time).total_seconds()
    )


    db.commit()


    return {

        "message": "Duration updated",

        "id": usage.id,

        "duration": usage.duration

    }