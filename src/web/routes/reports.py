from datetime import date as Date
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from src.api.reports import sum_period_endpoint
from src.auth import get_current_user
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
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
):
    if target_date is None:
        target_date = Date.today()

    report = sum_period_endpoint(
        target_date=target_date,
        period=period,
        session=session,
        current_user=current_user,
    )

    return templates.TemplateResponse(
        request=request, name="reports/reports_page.html", context={"report": report}
    )
