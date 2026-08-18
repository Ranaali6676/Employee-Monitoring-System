from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.team import Team
from app.schemas.team import TeamCreate, TeamResponse


router = APIRouter(
    prefix="/teams",
    tags=["Teams"]
)


@router.get("/", response_model=list[TeamResponse])
def get_teams(db: Session = Depends(get_db)):

    return (
        db.query(Team)
        .order_by(Team.id)
        .all()
    )


@router.post("/", response_model=TeamResponse)
def create_team(
    team: TeamCreate,
    db: Session = Depends(get_db)
):

    existing = (
        db.query(Team)
        .filter(Team.name == team.name)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Team already exists"
        )

    new_team = Team(
        name=team.name,
        description=team.description
    )

    db.add(new_team)
    db.commit()
    db.refresh(new_team)

    return new_team


@router.delete("/{team_id}")
def delete_team(
    team_id: int,
    db: Session = Depends(get_db)
):

    team = (
        db.query(Team)
        .filter(Team.id == team_id)
        .first()
    )

    if not team:
        raise HTTPException(
            status_code=404,
            detail="Team not found"
        )

    db.delete(team)
    db.commit()

    return {
        "message": "Team deleted successfully"
    }
