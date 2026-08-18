from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.alert import Alert
from app.schemas.alert import AlertCreate, AlertResponse

from datetime import datetime, timedelta
from app.models.agent import Agent


router = APIRouter(
    prefix="/alerts",
    tags=["Alerts"]
)

def check_offline_agents(db):

    agents = db.query(Agent).all()


    for agent in agents:


        if agent.last_seen < datetime.utcnow() - timedelta(minutes=5):


            existing_alert = (
                db.query(Alert)
                .filter(
                    Alert.employee_id == agent.employee_id,
                    Alert.alert_type == "Agent Offline",
                    Alert.status == "Unread"
                )
                .first()
            )


            if not existing_alert:


                new_alert = Alert(

                    employee_id=agent.employee_id,

                    title="Agent Offline",

                    message="Employee agent is offline",

                    alert_type="Agent Offline"

                )


                db.add(new_alert)



    db.commit()


# Create Alert

@router.post("/", response_model=AlertResponse)
def create_alert(
    alert: AlertCreate,
    db: Session = Depends(get_db)
):

    new_alert = Alert(

        employee_id=alert.employee_id,

        title=alert.title,

        message=alert.message,

        alert_type=alert.alert_type

    )


    db.add(new_alert)

    db.commit()

    db.refresh(new_alert)


    return new_alert




# Get Alerts

@router.get("/")
def get_alerts(
    db: Session = Depends(get_db)
):


    alerts = (
        db.query(Alert)
        .order_by(Alert.id.desc())
        .all()
    )


    return alerts




# Mark Alert Read

@router.put("/{alert_id}")
def mark_alert_read(
    alert_id:int,
    db:Session = Depends(get_db)
):

    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id)
        .first()
    )


    if not alert:

        raise HTTPException(
            status_code=404,
            detail="Alert not found"
        )


    alert.status = "Read"


    db.commit()


    return {
        "message":"Alert marked as read"
    }





# Delete Alert

@router.delete("/{alert_id}")
def delete_alert(
    alert_id:int,
    db:Session = Depends(get_db)
):

    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id)
        .first()
    )


    if not alert:

        raise HTTPException(
            status_code=404,
            detail="Alert not found"
        )


    db.delete(alert)

    db.commit()


    return {
        "message":"Alert deleted successfully"
    }