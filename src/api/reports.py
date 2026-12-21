from datetime import date as Date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.auth import get_current_user
from src.core.math_core import (
    calculate_bmr,
    calculate_macro,
    calculate_tdee,
    daily_calories,
    requirements_and_consumption_comparison,
    weightgoalratecalc,
)
from src.core.periods import (
    calculate_period,
    fill_missing_consumption_days,
)
from src.database.reports import (
    load_daily_consumption,
    report_average_weight_of_log,
    report_top_eaten_products,
)
from src.database.session import get_db
from src.database.users import load_userprofile_by_user_id
from src.enums import PeriodType
from src.models import User
from src.schemas import AvgWeightReport, Top3Report

router = APIRouter(tags=["Reports"])

# # # # # # # # # # # # # # # # # # # # # # # # REPORTS # # # # # # # # # # # # # # # # # # # # # # # #


@router.get("/reports/user_requirements")
def user_requirements_endpoint(
    session: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """ "
    Funkcja oblicza dzienne przewidywane spożycie użytkownika, zarówno kalorie jak i
    makroskładniki.
    """
    userprofile = load_userprofile_by_user_id(session=session, user_id=current_user.id)
    if not userprofile:
        raise HTTPException(status_code=404, detail="UserProfile not found.")
    bmr = calculate_bmr(
        userprofile.sex, userprofile.weight, userprofile.height, userprofile.birth_date
    )
    tdee = calculate_tdee(bmr, userprofile.activity_level)
    daily_change = weightgoalratecalc(userprofile.goal)
    target_calories = daily_calories(tdee, daily_change)
    macros = calculate_macro(target_calories)
    return {
        "bmr": bmr,
        "tdee": tdee,
        "target_calories": target_calories,
        "protein_min": macros["protein_min"],
        "protein_max": macros["protein_max"],
        "fat_min": macros["fat_min"],
        "fat_max": macros["fat_max"],
        "carbs_min": macros["carbs_min"],
        "carbs_max": macros["carbs_max"],
    }


@router.get(
    "/reports/user_consumption"
)  # funkcja obliczajaca ile uzytkownik rzeczywiscie spozywal w wybranym okresie
def user_consumption_endpoint(
    target_date: Date,
    period: PeriodType,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Funkcja wyliczająca na podstawie logów spożycie użytkownika w danym okresie czasu.
    """

    date_from, date_to = calculate_period(period, target_date)
    report = load_daily_consumption(session, date_from, date_to, current_user.id)
    period_report = fill_missing_consumption_days(date_from, date_to, report)
    return {
        "period": period,
        "date_from": date_from,
        "date_to": date_to,
        "period_report": period_report,
    }


@router.get("/reports/period_report")
def get_period_report_endpoint(
    target_date: Date,
    period: PeriodType,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    requirements = user_requirements_endpoint(session, current_user)
    consumption = user_consumption_endpoint(target_date, period, session, current_user)
    report_data = requirements_and_consumption_comparison(requirements, consumption)
    return report_data


@router.get("/reports/top", response_model=list[Top3Report])
def report_top_eaten_products_endpoint(
    session: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    report = report_top_eaten_products(session, current_user.id)
    return report


@router.get("/reports/avg", response_model=list[AvgWeightReport])
def report_average_weight_of_log_endpoint(
    session: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    report = report_average_weight_of_log(session, current_user.id)
    return report
