import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse, Response

from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)

from reportlab.lib.styles import getSampleStyleSheet


from app.core.database import get_db

from app.models.employee import Employee
from app.models.attendance import Attendance
from app.models.activity_log import ActivityLog
from app.models.screenshot import Screenshot
from app.models.app_usage import AppUsage
from app.models.website_usage import WebsiteUsage


router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


# ============================================================
# COMPANY SUMMARY REPORT
# ============================================================

@router.get("/summary")
def report_summary(
    db: Session = Depends(get_db)
):

    today = date.today()

    total_employees = (
        db.query(Employee)
        .count()
    )

    screenshots = (
        db.query(Screenshot)
        .filter(
            func.date(
                Screenshot.captured_at
            ) == today
        )
        .count()
    )

    activities = (
        db.query(ActivityLog)
        .filter(
            func.date(
                ActivityLog.created_at
            ) == today
        )
        .count()
    )

    apps = (
        db.query(AppUsage)
        .filter(
            func.date(
                AppUsage.start_time
            ) == today
        )
        .count()
    )

    websites = (
        db.query(WebsiteUsage)
        .filter(
            func.date(
                WebsiteUsage.start_time
            ) == today
        )
        .count()
    )

    return {

        "total_employees": total_employees,

        "screenshots_today": screenshots,

        "activity_today": activities,

        "applications_today": apps,

        "websites_today": websites

    }


# ============================================================
# EMPLOYEE REPORT
# ============================================================

@router.get("/employee/{employee_id}")
def employee_report(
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
        return {
            "message": "Employee not found"
        }

    attendance = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == employee_id
        )
        .count()
    )

    activity = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id == employee_id
        )
        .count()
    )

    screenshots = (
        db.query(Screenshot)
        .filter(
            Screenshot.employee_id == employee_id
        )
        .count()
    )

    apps = (
        db.query(AppUsage)
        .filter(
            AppUsage.employee_id == employee_id
        )
        .count()
    )

    websites = (
        db.query(WebsiteUsage)
        .filter(
            WebsiteUsage.employee_id == employee_id
        )
        .count()
    )

    return {

        "employee_id": employee.id,

        "name": employee.name,

        "attendance_records": attendance,

        "activity_logs": activity,

        "screenshots": screenshots,

        "applications_used": apps,

        "websites_visited": websites

    }


# ============================================================
# CSV EXPORT
# ============================================================

@router.get("/export/csv/{employee_id}")
def export_employee_csv(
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
        return {
            "message": "Employee not found"
        }

    attendance = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == employee_id
        )
        .count()
    )

    activity = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id == employee_id
        )
        .count()
    )

    screenshots = (
        db.query(Screenshot)
        .filter(
            Screenshot.employee_id == employee_id
        )
        .count()
    )

    apps = (
        db.query(AppUsage)
        .filter(
            AppUsage.employee_id == employee_id
        )
        .count()
    )

    websites = (
        db.query(WebsiteUsage)
        .filter(
            WebsiteUsage.employee_id == employee_id
        )
        .count()
    )

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow(
        [
            "Employee Report"
        ]
    )

    writer.writerow(
        [
            "Employee ID",
            "Name",
            "Attendance",
            "Activity Logs",
            "Screenshots",
            "Applications",
            "Websites"
        ]
    )

    writer.writerow(
        [
            employee.id,
            employee.name,
            attendance,
            activity,
            screenshots,
            apps,
            websites
        ]
    )

    output.seek(0)

    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={
            "Content-Disposition":
            f"attachment; filename={employee.name}_report.csv"
        }
    )


# ============================================================
# COMPANY PDF EXPORT
# DASHBOARD GENERATE REPORT
# ============================================================

@router.get("/export/pdf")
def export_company_pdf(
    selected_date: date = Query(None),
    db: Session = Depends(get_db)
):

    # --------------------------------------------------------
    # Selected date
    # --------------------------------------------------------

    if selected_date is None:
        selected_date = date.today()

    # --------------------------------------------------------
    # Total employees
    # --------------------------------------------------------

    total_employees = (
        db.query(Employee)
        .count()
    )

    # --------------------------------------------------------
    # Screenshots
    # --------------------------------------------------------

    screenshots = (
        db.query(Screenshot)
        .filter(
            func.date(
                Screenshot.captured_at
            ) == selected_date
        )
        .count()
    )

    # --------------------------------------------------------
    # Activity logs
    # --------------------------------------------------------

    activities = (
        db.query(ActivityLog)
        .filter(
            func.date(
                ActivityLog.created_at
            ) == selected_date
        )
        .count()
    )

    # --------------------------------------------------------
    # Applications
    # --------------------------------------------------------

    apps = (
        db.query(AppUsage)
        .filter(
            func.date(
                AppUsage.start_time
            ) == selected_date
        )
        .count()
    )

    # --------------------------------------------------------
    # Websites
    # --------------------------------------------------------

    websites = (
        db.query(WebsiteUsage)
        .filter(
            func.date(
                WebsiteUsage.start_time
            ) == selected_date
        )
        .count()
    )

    # --------------------------------------------------------
    # PDF BUFFER
    # --------------------------------------------------------

    buffer = io.BytesIO()

    pdf = SimpleDocTemplate(
        buffer
    )

    styles = getSampleStyleSheet()

    content = []

    # --------------------------------------------------------
    # TITLE
    # --------------------------------------------------------

    content.append(
        Paragraph(
            "Employee Monitoring Report",
            styles["Title"]
        )
    )

    content.append(
        Spacer(
            1,
            20
        )
    )

    # --------------------------------------------------------
    # DATE
    # --------------------------------------------------------

    content.append(
        Paragraph(
            f"Report Date: {selected_date}",
            styles["Heading2"]
        )
    )

    content.append(
        Spacer(
            1,
            15
        )
    )

    # --------------------------------------------------------
    # REPORT DATA
    # --------------------------------------------------------

    report_data = [

        f"Total Employees: {total_employees}",

        f"Screenshots: {screenshots}",

        f"Activity Logs: {activities}",

        f"Applications Used: {apps}",

        f"Websites Visited: {websites}"

    ]

    for item in report_data:

        content.append(
            Paragraph(
                item,
                styles["Normal"]
            )
        )

        content.append(
            Spacer(
                1,
                10
            )
        )

    # --------------------------------------------------------
    # BUILD PDF
    # --------------------------------------------------------

    pdf.build(
        content
    )

    buffer.seek(0)

    # --------------------------------------------------------
    # DOWNLOAD PDF
    # --------------------------------------------------------

    return Response(

        content=buffer.getvalue(),

        media_type="application/pdf",

        headers={

            "Content-Disposition":
            f"attachment; filename=employee_monitoring_report_{selected_date}.pdf"

        }

    )


# ============================================================
# EMPLOYEE PDF EXPORT
# ============================================================

@router.get("/export/pdf/{employee_id}")
def export_employee_pdf(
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
        return {
            "message": "Employee not found"
        }

    attendance = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == employee_id
        )
        .count()
    )

    activity = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id == employee_id
        )
        .count()
    )

    screenshots = (
        db.query(Screenshot)
        .filter(
            Screenshot.employee_id == employee_id
        )
        .count()
    )

    apps = (
        db.query(AppUsage)
        .filter(
            AppUsage.employee_id == employee_id
        )
        .count()
    )

    websites = (
        db.query(WebsiteUsage)
        .filter(
            WebsiteUsage.employee_id == employee_id
        )
        .count()
    )

    buffer = io.BytesIO()

    pdf = SimpleDocTemplate(
        buffer
    )

    styles = getSampleStyleSheet()

    content = []

    content.append(
        Paragraph(
            "Employee Monitoring Report",
            styles["Title"]
        )
    )

    content.append(
        Spacer(
            1,
            20
        )
    )

    report_data = [

        f"Employee ID: {employee.id}",

        f"Name: {employee.name}",

        f"Attendance Records: {attendance}",

        f"Activity Logs: {activity}",

        f"Screenshots: {screenshots}",

        f"Applications Used: {apps}",

        f"Websites Visited: {websites}"

    ]

    for item in report_data:

        content.append(
            Paragraph(
                item,
                styles["Normal"]
            )
        )

        content.append(
            Spacer(
                1,
                10
            )
        )

    pdf.build(
        content
    )

    buffer.seek(0)

    return Response(

        content=buffer.getvalue(),

        media_type="application/pdf",

        headers={

            "Content-Disposition":
            f"attachment; filename={employee.name}_report.pdf"

        }

    )