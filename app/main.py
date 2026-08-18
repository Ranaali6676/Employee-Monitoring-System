from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from datetime import datetime, timedelta
import asyncio

from app.core.database import engine, Base, SessionLocal

# ============================================================
# MODELS
# ============================================================

from app.models.employee import Employee
from app.models.attendance import Attendance
from app.models.activity_log import ActivityLog
from app.models.screenshot import Screenshot
from app.models.agent import Agent
from app.models.app_usage import AppUsage
from app.models.activity_status import ActivityStatus
from app.models.website_usage import WebsiteUsage
from app.models import alert
from app.models import team
from app.models.productivity import Productivity
from app.models.work_session import WorkSession
from app.models.application_category import ApplicationCategory
from app.models.website_category import WebsiteCategory
from app.models.admin import Admin
from app.models.daily_activity import DailyActivity

# ============================================================
# ROUTERS
# ============================================================

from app.api.employees import router as employee_router
from app.api.attendance import router as attendance_router
from app.api.activity_logs import router as activity_router
from app.api.screenshots import router as screenshot_router
from app.api.timeline import router as timeline_router
from app.api.work_session import router as work_session_router

from app.api import agents
from app.api import app_usage
from app.api import activity_status
from app.api import website_usage
from app.api import dashboard
from app.api import productivity
from app.api import reports
from app.api import alerts
from app.api import teams
from app.api import auth

from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse


# ============================================================
# CREATE TABLES
# ============================================================

Base.metadata.create_all(bind=engine)


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="Employee Monitoring System API",
    version="1.0.0",
    docs_url=None,
    redoc_url=None
)


# ============================================================
# STATIC / UPLOADS
# ============================================================

app.mount(
    "/uploads",
    StaticFiles(directory="uploads"),
    name="uploads"
)

app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)


# ============================================================
# SWAGGER
# ============================================================

@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui():

    html = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="Employee Monitoring System API",
        swagger_favicon_url="https://fastapi.tiangolo.com/img/favicon.png"
    ).body.decode()

    html = html.replace(
        "</head>",
        """
        <link rel="stylesheet" href="/static/swagger.css">
        </head>
        """
    )

    return HTMLResponse(content=html)


# ============================================================
# BACKGROUND OFFLINE / AUTO CHECKOUT CHECKER
# ============================================================

async def background_agent_checker():

    print("Background agent checker started")

    while True:

        db = SessionLocal()

        try:

            # ------------------------------------------------
            # Call central agent checker
            # ------------------------------------------------

            agents.check_offline_agents(db)

            print(
                "Background agent/session check completed"
            )

        except Exception as e:

            print(
                "Background checker error:",
                e
            )

            db.rollback()

        finally:

            db.close()

        # ----------------------------------------------------
        # Run every 30 seconds
        # ----------------------------------------------------

        await asyncio.sleep(30)


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
async def startup_event():

    print(
        "Employee Monitoring System starting..."
    )

    asyncio.create_task(
        background_agent_checker()
    )

    print(
        "Background agent checker scheduled"
    )


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ROUTERS
# ============================================================

app.include_router(
    employee_router
)

app.include_router(
    attendance_router
)

app.include_router(
    activity_router
)

app.include_router(
    screenshot_router
)

app.include_router(
    agents.router
)

app.include_router(
    app_usage.router
)

app.include_router(
    activity_status.router
)

app.include_router(
    website_usage.router
)

app.include_router(
    dashboard.router
)

app.include_router(
    productivity.router
)

app.include_router(
    reports.router
)

app.include_router(
    alerts.router
)

app.include_router(
    teams.router
)

app.include_router(
    timeline_router
)

app.include_router(
    work_session_router
)

app.include_router(
    auth.router
)


# ============================================================
# HOME
# ============================================================

@app.get("/")
def home():

    return {
        "message": "Employee Monitoring System API",
        "status": "Running"
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    try:

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            )

        return {
            "server": "Online",
            "database": "Connected"
        }

    except Exception as e:

        return {
            "server": "Online",
            "database": "Disconnected",
            "error": str(e)
        }