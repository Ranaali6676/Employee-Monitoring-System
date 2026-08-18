import os

import bcrypt
from dotenv import load_dotenv

from app.core.database import SessionLocal
from app.models.admin import Admin


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()


# ============================================================
# ADMIN CONFIGURATION
# ============================================================

email = "admin@ems.com"

password = os.getenv("ADMIN_PASSWORD")

if not password:
    raise RuntimeError(
        "ADMIN_PASSWORD is not configured in .env"
    )


# ============================================================
# DATABASE
# ============================================================

db = SessionLocal()


try:

    existing_admin = (
        db.query(Admin)
        .filter(
            Admin.email == email
        )
        .first()
    )

    if existing_admin:

        print("Admin already exists")

    else:

        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        admin = Admin(
            name="Admin",
            email=email,
            password_hash=password_hash
        )

        db.add(admin)
        db.commit()

        print("Admin created successfully")


finally:

    db.close()