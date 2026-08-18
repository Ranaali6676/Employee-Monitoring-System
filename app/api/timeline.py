from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.models.app_usage import AppUsage
from app.models.activity_log import ActivityLog


router = APIRouter(
    prefix="/timeline",
    tags=["Timeline"]
)



@router.get("/{employee_id}")
def employee_timeline(
    employee_id:int,
    db:Session = Depends(get_db)
):

    timeline = []


    # App Usage Data

    apps = db.query(AppUsage).filter(
        AppUsage.employee_id == employee_id
    ).all()



    for app in apps:

        timeline.append({

            "type":"Application",

            "name":app.application_name,

            "status":"Active",

            "duration":app.duration,

            "time":app.start_time

        })




    # Activity Logs Data

    activities = db.query(ActivityLog).filter(
        ActivityLog.employee_id == employee_id
    ).all()



    for activity in activities:

        timeline.append({

            "type":"Activity",

            "name":activity.activity,

            "status":activity.status,

            "duration":activity.duration,

            "time":activity.created_at

        })



    # Latest first

    timeline.sort(
        key=lambda x:x["time"],
        reverse=True
    )


    return timeline