from datetime import date as Date
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from src.api.reports import (
    daily_macro_report,
    weekly_macro_report,
    monthly_macro_report,
    yearly_macro_report,
)
from src.auth import get_current_user
from src.core.periods import months_list, weekdays_list
from src.database.session import get_db
from src.enums import PeriodType
from src.models import User

router = APIRouter()

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")

macros_list = [
    "białko",
    "tłuszcze",
    "węglowodany"
]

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

    if period == PeriodType.day:
        report_data = daily_macro_report(
            target_date=target_date, 
            session=session, 
            current_user=current_user)
    elif period == PeriodType.week:
        report_data = weekly_macro_report(
            target_date=target_date, 
            session=session, 
            current_user=current_user)
    elif period == PeriodType.month:
        report_data = monthly_macro_report(
            target_date=target_date, 
            session=session, 
            current_user=current_user)
    elif period == PeriodType.year:
        report_data = yearly_macro_report(
            target_date=target_date, 
            session=session, 
            current_user=current_user)
    
    return templates.TemplateResponse(
        request=request,
        name="reports/reports_page.html",
        context={
            "report_data": report_data,
            "weekdays_list": weekdays_list,
            "months_list": months_list,
            "macros_list": macros_list
        },
    )
