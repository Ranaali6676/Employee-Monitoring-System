from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.screenshot import Screenshot

import os
import shutil
from uuid import uuid4


router = APIRouter(
    prefix="/screenshots",
    tags=["Screenshots"]
)


# ==========================
# Upload Screenshot
# ==========================

@router.post("/upload")
def upload_screenshot(

    employee_id: int = Form(...),

    image: UploadFile = File(...),

    db: Session = Depends(get_db)

):

    os.makedirs("uploads/screenshots", exist_ok=True)

    extension = image.filename.split(".")[-1]

    filename = f"{uuid4()}.{extension}"

    filepath = os.path.join(
        "uploads",
        "screenshots",
        filename
    )

    with open(filepath, "wb") as buffer:

        shutil.copyfileobj(
            image.file,
            buffer
        )

    new_screenshot = Screenshot(

        employee_id=employee_id,

        image_path=filepath

    )

    db.add(new_screenshot)

    db.commit()

    db.refresh(new_screenshot)

    return new_screenshot


# ==========================
# Get All Screenshots
# ==========================

@router.get("/")
def get_screenshots(

    db: Session = Depends(get_db)

):

    return db.query(Screenshot).all()


# ==========================
# Delete Screenshot
# ==========================

@router.delete("/{screenshot_id}")
def delete_screenshot(

    screenshot_id: int,

    db: Session = Depends(get_db)

):

    record = db.query(Screenshot).filter(

        Screenshot.id == screenshot_id

    ).first()

    if not record:

        raise HTTPException(

            status_code=404,

            detail="Screenshot not found"

        )

    if os.path.exists(record.image_path):

        os.remove(record.image_path)

    db.delete(record)

    db.commit()

    return {

        "message": "Screenshot deleted successfully"

    }