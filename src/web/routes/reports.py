from datetime import date as Date
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from src.api.reports import get_period_report_endpoint
from src.auth import get_current_user
from src.core.math_core import aggregate_monthly_reports
from src.core.periods import months_list, weekdays_list
from src.database.session import get_db
from src.enums import PeriodType
from src.models import User

router = APIRouter()

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")


@router.get("/reports_page")
def reports_page(
    request: Request,
    target_date: Date | None = None,
    period: PeriodType = PeriodType.day,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if target_date is None:
        target_date = Date.today()

    report_data = get_period_report_endpoint(target_date, period, session, current_user)
    monthly_report = (
        aggregate_monthly_reports(report_data) if period == PeriodType.year else {}
    )
    return templates.TemplateResponse(
        request=request,
        name="reports/reports_page.html",
        context={
            "report_data": report_data,
            "weekdays_list": weekdays_list,
            "monthly_report": monthly_report,
            "months_list": months_list,
        },
    )
