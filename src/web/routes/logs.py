from datetime import date as Date
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from src.api.logs import (
    create_log_endpoint,
    get_logs_by_date_endpoint,
    get_logs_endpoint,
)
from src.api.products import get_products
from src.auth import get_current_user
from src.database.session import get_db
from src.models import User
from src.schemas import LogCreate

router = APIRouter()

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")


@router.get("/logs_page")
def logs_page(
    request: Request,
    phrase: Date | Literal[""] | None = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
):
    if phrase:
        logs = get_logs_by_date_endpoint(
            target_date=phrase, session=session, current_user=current_user
        )
    else:
        logs = get_logs_endpoint(session=session, current_user=current_user)
    return templates.TemplateResponse(
        request=request, name="logs/logs_page.html", context={"logs": logs}
    )


@router.get("/add_log_page")
def add_product_page(
    request: Request,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    products = get_products(session=session, current_user=current_user)

    return templates.TemplateResponse(
        request=request, name="logs/add_log_page.html", context={"products": products}
    )


@router.post("/add_log_page")
def add_product_on_page(
    request: Request,
    log: LogCreate = Form(),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
):
    try:
        create_log_endpoint(
            log_data=log,
            current_user=current_user,
            session=session,
        )
    except HTTPException as exc:
        if exc.status_code != 404:
            raise

        return templates.TemplateResponse(
            request=request,
            name="logs/add_log_page.html",
            context={
                "error": "Produkt nie istnieje albo nie jest dostępny.",
                "log": log,
            },
            status_code=404,
        )
    return RedirectResponse(url="/logs_page", status_code=303)
