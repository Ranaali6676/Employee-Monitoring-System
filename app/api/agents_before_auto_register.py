from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from uuid import uuid4
from datetime import datetime, timezone

from app.core.database import get_db

from app.models.agent import Agent
from app.models.employee import Employee

from app.api.work_session import (
    update_running_session
)


router = APIRouter(
    prefix="/agents",
    tags=["Agents"]
)


# ============================================================
# SETTINGS
# ============================================================

OFFLINE_TIMEOUT_SECONDS = 120


# ============================================================
# UTC NOW
# ============================================================

def utc_now():
    """
    Database uses naive UTC datetime.
    """

    return datetime.utcnow()


# ============================================================
# NORMALIZE DATETIME
# ============================================================

def normalize_utc(dt):

    if dt is None:
        return None

    if dt.tzinfo is None:
        return dt

    return (
        dt.astimezone(timezone.utc)
        .replace(tzinfo=None)
    )


# ============================================================
# CHECK OFFLINE AGENTS
# ============================================================

def check_offline_agents(
    db: Session
):

    now = utc_now()

    agents = (
        db.query(Agent)
        .filter(
            Agent.status == "Online"
        )
        .all()
    )

    for agent in agents:

        if not agent.last_seen:
            continue

        last_seen = normalize_utc(
            agent.last_seen
        )

        elapsed = (
            now -
            last_seen
        ).total_seconds()

        # ----------------------------------------------------
        # Agent offline
        # ----------------------------------------------------

        if elapsed > OFFLINE_TIMEOUT_SECONDS:

            agent.status = "Offline"

            employee = (
                db.query(Employee)
                .filter(
                    Employee.id ==
                    agent.employee_id
                )
                .first()
            )

            if employee:
                employee.status = "Offline"

            # IMPORTANT:
            #
            # WorkSession is NOT completed.
            #
            # Agent can restart/reconnect and continue
            # the same running session.

    db.commit()


# ============================================================
# REGISTER AGENT
# ============================================================

@router.post("/register")
def register_agent(
    employee_id: int,
    device_name: str,
    db: Session = Depends(get_db)
):

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    if not employee:

        return {
            "message": "Employee not found"
        }

    existing_agent = (
        db.query(Agent)
        .filter(
            Agent.employee_id == employee_id,
            Agent.device_name == device_name
        )
        .first()
    )

    # ========================================================
    # EXISTING AGENT
    # ========================================================

    if existing_agent:

        existing_agent.status = "Online"

        existing_agent.last_seen = utc_now()

        employee.status = "Online"

        db.commit()

        db.refresh(
            existing_agent
        )

        return {
            "message": "Agent Already Exists",
            "agent_id": existing_agent.id,
            "employee_id": existing_agent.employee_id,
            "device_name": existing_agent.device_name,
            "agent_key": existing_agent.agent_key,
            "status": existing_agent.status
        }

    # ========================================================
    # NEW AGENT
    # ========================================================

    agent_key = str(
        uuid4()
    )

    new_agent = Agent(
        employee_id=employee_id,
        device_name=device_name,
        agent_key=agent_key,
        status="Online",
        last_seen=utc_now()
    )

    db.add(new_agent)

    employee.status = "Online"

    db.commit()

    db.refresh(
        new_agent
    )

    return {
        "message": "Agent Registered Successfully",
        "agent_id": new_agent.id,
        "employee_id": new_agent.employee_id,
        "device_name": new_agent.device_name,
        "agent_key": new_agent.agent_key,
        "status": new_agent.status
    }


# ============================================================
# AGENT HEARTBEAT
# ============================================================

@router.post("/heartbeat")
def agent_heartbeat(
    agent_key: str,
    db: Session = Depends(get_db)
):

    agent = (
        db.query(Agent)
        .filter(
            Agent.agent_key == agent_key
        )
        .first()
    )

    if not agent:

        return {
            "message": "Agent not found"
        }

    now = utc_now()

    # --------------------------------------------------------
    # Update agent
    # --------------------------------------------------------

    agent.status = "Online"

    agent.last_seen = now

    # --------------------------------------------------------
    # Update employee
    # --------------------------------------------------------

    employee = (
        db.query(Employee)
        .filter(
            Employee.id ==
            agent.employee_id
        )
        .first()
    )

    if employee:

        employee.status = "Online"

    # --------------------------------------------------------
    # Update running work session
    #
    # Idle is NOT subtracted.
    # Only 1 PM - 2 PM lunch is subtracted.
    # --------------------------------------------------------

    update_running_session(
        employee_id=agent.employee_id,
        heartbeat_time=now,
        db=db
    )

    # --------------------------------------------------------
    # Check other agents
    # --------------------------------------------------------

    check_offline_agents(
        db
    )

    db.commit()

    return {
        "message": "Heartbeat received",
        "agent_id": agent.id,
        "employee_id": agent.employee_id,
        "device_name": agent.device_name,
        "status": agent.status,
        "last_seen": agent.last_seen
    }


# ============================================================
# GET ALL AGENTS
# ============================================================

@router.get("/")
def get_agents(
    db: Session = Depends(get_db)
):

    check_offline_agents(
        db
    )

    agents = (
        db.query(Agent)
        .all()
    )

    return agents