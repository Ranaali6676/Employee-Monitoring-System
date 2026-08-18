from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.models.employee import Employee
from app.models.agent import Agent

from app.schemas.employee import (
    EmployeeCreate,
    EmployeeResponse
)


router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)


# ============================================================
# CREATE EMPLOYEE
# ============================================================

@router.post(
    "/",
    response_model=EmployeeResponse
)
def create_employee(
    employee: EmployeeCreate,
    db: Session = Depends(get_db)
):

    new_employee = Employee(
        name=employee.name,
        email=employee.email,
        department=employee.department,
        designation=employee.designation
    )

    db.add(new_employee)

    db.commit()

    db.refresh(new_employee)

    return new_employee


# ============================================================
# GET ALL EMPLOYEES
# ============================================================

@router.get("/")
def get_employees(
    db: Session = Depends(get_db)
):

    employees = (
        db.query(Employee)
        .order_by(Employee.id.asc())
        .all()
    )

    return employees


# ============================================================
# GET SINGLE EMPLOYEE
# ============================================================

@router.get("/{employee_id}")
def get_employee(
    employee_id: int,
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

        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return employee


# ============================================================
# UPDATE EMPLOYEE
# ============================================================

@router.put(
    "/{employee_id}",
    response_model=EmployeeResponse
)
def update_employee(
    employee_id: int,
    employee: EmployeeCreate,
    db: Session = Depends(get_db)
):

    emp = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    if not emp:

        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    emp.name = employee.name
    emp.email = employee.email
    emp.department = employee.department
    emp.designation = employee.designation

    db.commit()

    db.refresh(emp)

    return emp


# ============================================================
# ASSIGN AGENT TO EMPLOYEE
# ============================================================

@router.put(
    "/{employee_id}/assign-agent/{agent_id}"
)
def assign_agent_to_employee(
    employee_id: int,
    agent_id: int,
    db: Session = Depends(get_db)
):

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
    # Find agent
    # --------------------------------------------------------

    agent = (
        db.query(Agent)
        .filter(
            Agent.id == agent_id
        )
        .first()
    )

    if not agent:

        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    # --------------------------------------------------------
    # Check whether this agent is already assigned
    # --------------------------------------------------------

    if (
        agent.employee_id
        and agent.employee_id != employee_id
    ):

        old_employee = (
            db.query(Employee)
            .filter(
                Employee.id == agent.employee_id
            )
            .first()
        )

        # Remove old employee's online state if
        # this was the only agent assigned to them.
        if old_employee:

            other_agent = (
                db.query(Agent)
                .filter(
                    Agent.employee_id ==
                    old_employee.id,
                    Agent.id != agent.id
                )
                .first()
            )

            if not other_agent:

                old_employee.status = "Offline"

    # --------------------------------------------------------
    # Assign agent
    # --------------------------------------------------------

    agent.employee_id = employee_id

    # Keep current agent status.
    # If the agent is currently sending heartbeat,
    # it will become Online automatically.
    if agent.status not in ["Online", "Offline"]:

        agent.status = "Offline"

    # --------------------------------------------------------
    # Employee status
    # --------------------------------------------------------

    if agent.status == "Online":

        employee.status = "Online"

    else:

        employee.status = "Offline"

    db.commit()

    db.refresh(employee)
    db.refresh(agent)

    return {

        "message": "Agent assigned successfully",

        "employee": {
            "id": employee.id,
            "name": employee.name,
            "status": employee.status
        },

        "agent": {
            "id": agent.id,
            "employee_id": agent.employee_id,
            "device_name": agent.device_name,
            "installation_id": agent.installation_id,
            "agent_key": agent.agent_key,
            "status": agent.status
        }
    }


# ============================================================
# DELETE EMPLOYEE
# ============================================================

@router.delete(
    "/{employee_id}"
)
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db)
):

    emp = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    if not emp:

        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    # --------------------------------------------------------
    # Prevent deleting an employee that has agents
    # --------------------------------------------------------

    assigned_agents = (
        db.query(Agent)
        .filter(
            Agent.employee_id == employee_id
        )
        .count()
    )

    if assigned_agents > 0:

        raise HTTPException(
            status_code=400,
            detail=(
                "Employee has assigned agent(s). "
                "Unassign the agent before deleting "
                "the employee."
            )
        )

    db.delete(emp)

    db.commit()

    return {
        "message": "Employee deleted successfully"
    }