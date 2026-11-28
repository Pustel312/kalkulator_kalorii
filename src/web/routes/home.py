from pathlib import Path

from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates

from src.auth import get_current_user
from src.models import User

router = APIRouter()

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")


@router.get("/")
def register_page(
    request: Request,
    current_user: User = Depends(get_current_user)):
    return templates.TemplateResponse(request=request, name="home.html")
