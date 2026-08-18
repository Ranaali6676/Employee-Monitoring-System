from fastapi import APIRouter, Depends, HTTPException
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

# Agent is considered Offline when heartbeat is missing
# for more than 120 seconds.
OFFLINE_TIMEOUT_SECONDS = 120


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

    if dt.tzinfo is None:
        return dt

    return (
        dt
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )


# ============================================================
# CHECK OFFLINE AGENTS
# ============================================================

def check_offline_agents(db: Session):

    now = utc_now()

    agents = (
        db.query(Agent)
        .all()
    )

    changed = False

    for agent in agents:

        if not agent.last_seen:
            continue

        last_seen = normalize_utc(
            agent.last_seen
        )

        elapsed = (
            now - last_seen
        ).total_seconds()

        # ----------------------------------------------------
        # HEARTBEAT TIMEOUT
        # ----------------------------------------------------

        if elapsed > OFFLINE_TIMEOUT_SECONDS:

            if agent.status != "Offline":

                agent.status = "Offline"

                changed = True

            # ------------------------------------------------
            # Employee status
            # ------------------------------------------------

            if agent.employee_id:

                employee = (
                    db.query(Employee)
                    .filter(
                        Employee.id == agent.employee_id
                    )
                    .first()
                )

                if employee:

                    if employee.status != "Offline":

                        employee.status = "Offline"

                        changed = True

    if changed:

        db.commit()

    return changed


# ============================================================
# REGISTER AGENT - MANUAL
# ============================================================

@router.post("/register")
def register_agent(
    employee_id: int,
    device_name: str,
    db: Session = Depends(get_db)
):

    check_offline_agents(db)

    # --------------------------------------------------------
    # Find employee
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Find existing agent for this employee/device
    # --------------------------------------------------------

    existing_agent = (
        db.query(Agent)
        .filter(
            Agent.employee_id == employee_id,
            Agent.device_name == device_name
        )
        .first()
    )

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
            "installation_id": existing_agent.installation_id,
            "status": existing_agent.status
        }

    # --------------------------------------------------------
    # Create new agent
    # --------------------------------------------------------

    new_agent = Agent(
        employee_id=employee_id,
        device_name=device_name,
        installation_id=None,
        agent_key=str(uuid4()),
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
        "installation_id": new_agent.installation_id,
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

    # --------------------------------------------------------
    # Mark old agents offline first
    # --------------------------------------------------------

    check_offline_agents(db)

    # --------------------------------------------------------
    # Find agent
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
            detail="Agent not found"
        )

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
            Employee.id == agent.employee_id
        )
        .first()
    )

    if employee:

        employee.status = "Online"

    # --------------------------------------------------------
    # Update running work session
    # --------------------------------------------------------

    if agent.employee_id:

        update_running_session(
            employee_id=agent.employee_id,
            heartbeat_time=now,
            db=db
        )

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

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

    check_offline_agents(db)

    agents_list = (
        db.query(Agent)
        .all()
    )

    return agents_list


# ============================================================
# AUTOMATIC DEVICE REGISTRATION
# ============================================================

@router.post("/auto-register")
def auto_register_agent(
    device_name: str,
    installation_id: str,
    db: Session = Depends(get_db)
):

    """
    Automatically register a Windows installation.

    installation_id uniquely identifies the Windows installation.

    The same installation will always receive the same:
        - agent_id
        - employee_id
        - agent_key
    """

    # --------------------------------------------------------
    # Validate installation ID
    # --------------------------------------------------------

    installation_id = (
        installation_id or ""
    ).strip()

    device_name = (
        device_name or ""
    ).strip()

    if not installation_id:

        raise HTTPException(
            status_code=400,
            detail="installation_id is required"
        )

    if not device_name:

        raise HTTPException(
            status_code=400,
            detail="device_name is required"
        )

    # --------------------------------------------------------
    # Mark stale agents offline
    # --------------------------------------------------------

    check_offline_agents(db)

    # ========================================================
    # FIND EXISTING INSTALLATION
    # ========================================================

    existing_agent = (
        db.query(Agent)
        .filter(
            Agent.installation_id == installation_id
        )
        .first()
    )

    if existing_agent:

        existing_agent.device_name = device_name

        existing_agent.status = "Online"

        existing_agent.last_seen = utc_now()

        # ----------------------------------------------------
        # Existing employee
        # ----------------------------------------------------

        employee = None

        if existing_agent.employee_id:

            employee = (
                db.query(Employee)
                .filter(
                    Employee.id ==
                    existing_agent.employee_id
                )
                .first()
            )

        if employee:

            employee.status = "Online"

        db.commit()

        db.refresh(
            existing_agent
        )

        return {
            "message": "Agent Already Registered",
            "agent_id": existing_agent.id,
            "employee_id": existing_agent.employee_id,
            "device_name": existing_agent.device_name,
            "agent_key": existing_agent.agent_key,
            "installation_id": existing_agent.installation_id,
            "status": existing_agent.status
        }

    # ========================================================
    # CHECK DEVICE NAME
    # ========================================================

    # If an old agent exists with the same device name
    # but without installation_id, don't create another
    # duplicate agent.

    old_agent = (
        db.query(Agent)
        .filter(
            Agent.device_name == device_name
        )
        .first()
    )

    if old_agent and not old_agent.installation_id:

        old_agent.installation_id = installation_id

        old_agent.status = "Online"

        old_agent.last_seen = utc_now()

        employee = None

        if old_agent.employee_id:

            employee = (
                db.query(Employee)
                .filter(
                    Employee.id ==
                    old_agent.employee_id
                )
                .first()
            )

        if employee:

            employee.status = "Online"

        db.commit()

        db.refresh(
            old_agent
        )

        return {
            "message": "Existing Agent Linked",
            "agent_id": old_agent.id,
            "employee_id": old_agent.employee_id,
            "device_name": old_agent.device_name,
            "agent_key": old_agent.agent_key,
            "installation_id": old_agent.installation_id,
            "status": old_agent.status
        }

    # ========================================================
    # CREATE NEW EMPLOYEE
    # ========================================================

    new_employee = Employee(
        name="Unassigned",
        status="Online"
    )

    db.add(
        new_employee
    )

    db.flush()

    # ========================================================
    # CREATE NEW AGENT
    # ========================================================

    new_agent = Agent(
        employee_id=new_employee.id,
        device_name=device_name,
        installation_id=installation_id,
        agent_key=str(uuid4()),
        status="Online",
        last_seen=utc_now()
    )

    db.add(
        new_agent
    )

    db.commit()

    db.refresh(
        new_employee
    )

    db.refresh(
        new_agent
    )

    return {
        "message": "Agent Registered Successfully",
        "employee_id": new_employee.id,
        "agent_id": new_agent.id,
        "device_name": new_agent.device_name,
        "agent_key": new_agent.agent_key,
        "installation_id": new_agent.installation_id,
        "status": new_agent.status
    }