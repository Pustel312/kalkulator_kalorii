from datetime import date as Date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.auth import get_current_user
from src.core.math_core import (
    calculate_bmr,
    calculate_macro,
    calculate_period_requirements,
    calculate_tdee,
    calories_comparison,
    daily_calories,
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
from src.typed_dicts import (
    DailyMacroReport,
    DailyRequirements,
    MonthlyMacroReport,
    PeriodConsumption,
    WeeklyMacroReport,
    YearlyMacroReport,
)

router = APIRouter(tags=["Reports"])

# # # # # # # # # # # # # # # # # # # # # # # # REPORTS # # # # # # # # # # # # # # # # # # # # # # # #


def user_requirements(session: Session, current_user: User) -> DailyRequirements:
    """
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


def user_consumption(
    target_date: Date,
    period: PeriodType,
    session: Session,
    current_user: User,
) -> PeriodConsumption:
    """
    Funkcja wyliczająca na podstawie logów spożycie użytkownika w danym okresie czasu. Funkcja pomocnicza dla konkretnych funkcji okresowych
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


def daily_macro_report(
    target_date: Date,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    daily_requirements = user_requirements(session, current_user)
    daily_consumption = user_consumption(
        target_date, PeriodType.day, session, current_user
    )
    daily_calories_comp = calories_comparison(
        daily_requirements["target_calories"],
        daily_consumption["period_report"][target_date]["calories"],
    )

    return {
        "period": PeriodType.day,
        "date_from": daily_consumption["date_from"],
        "date_to": daily_consumption["date_to"],
        "requirements": daily_requirements,
        "consumption": daily_consumption["period_report"][target_date],
        "calorie_balance": daily_calories_comp,
    }


def weekly_macro_report(
    target_date: Date,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeeklyMacroReport:

    daily_requirements = user_requirements(session, current_user)
    weekly_consumption = user_consumption(
        target_date, PeriodType.week, session, current_user
    )
    weekly_requirements = calculate_period_requirements(
        daily_requirements,
        weekly_consumption["date_from"],
        weekly_consumption["date_to"],
    )

    calories = 0
    protein = 0
    fat = 0
    carbs = 0

    for day in weekly_consumption["period_report"].values():
        calories += day["calories"]
        protein += day["protein"]
        fat += day["fat"]
        carbs += day["carbs"]

    weekly_calories_comp = calories_comparison(
        weekly_requirements["target_calories"], calories
    )

    days: dict[Date, DailyMacroReport] = {}

    for date, day in weekly_consumption["period_report"].items():
        calories_comp = calories_comparison(
            daily_requirements["target_calories"], day["calories"]
        )

        days[date] = {
            "period": PeriodType.day,
            "date_from": date,
            "date_to": date,
            "requirements": daily_requirements,
            "consumption": day,
            "calorie_balance": calories_comp,
        }

    return {
        "period": PeriodType.week,
        "date_from": weekly_consumption["date_from"],
        "date_to": weekly_consumption["date_to"],
        "requirements": weekly_requirements,
        "consumption": {
            "calories": calories,
            "protein": protein,
            "fat": fat,
            "carbs": carbs,
        },
        "calorie_balance": weekly_calories_comp,
        "days": days,
    }


def monthly_macro_report(
    target_date: Date,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MonthlyMacroReport:

    daily_requirements = user_requirements(session, current_user)
    monthly_consumption = user_consumption(
        target_date, PeriodType.month, session, current_user
    )
    monthly_requirements = calculate_period_requirements(
        daily_requirements,
        monthly_consumption["date_from"],
        monthly_consumption["date_to"],
    )

    calories = 0
    protein = 0
    fat = 0
    carbs = 0

    for day in monthly_consumption["period_report"].values():
        calories += day["calories"]
        protein += day["protein"]
        fat += day["fat"]
        carbs += day["carbs"]

    monthly_calories_comp = calories_comparison(
        monthly_requirements["target_calories"], calories
    )

    days: dict[Date, DailyMacroReport] = {}

    for date, day in monthly_consumption["period_report"].items():
        calories_comp = calories_comparison(
            daily_requirements["target_calories"], day["calories"]
        )

        days[date] = {
            "period": PeriodType.day,
            "date_from": date,
            "date_to": date,
            "requirements": daily_requirements,
            "consumption": day,
            "calorie_balance": calories_comp,
        }

    return {
        "period": PeriodType.month,
        "date_from": monthly_consumption["date_from"],
        "date_to": monthly_consumption["date_to"],
        "requirements": monthly_requirements,
        "consumption": {
            "calories": calories,
            "protein": protein,
            "fat": fat,
            "carbs": carbs,
        },
        "calorie_balance": monthly_calories_comp,
        "days": days,
    }


def yearly_macro_report(
    target_date: Date,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> YearlyMacroReport:

    daily_requirements = user_requirements(session, current_user)
    yearly_consumption = user_consumption(
        target_date, PeriodType.year, session, current_user
    )
    yearly_requirements = calculate_period_requirements(
        daily_requirements,
        yearly_consumption["date_from"],
        yearly_consumption["date_to"],
    )

    calories = 0
    protein = 0
    fat = 0
    carbs = 0

    for day in yearly_consumption["period_report"].values():
        calories += day["calories"]
        protein += day["protein"]
        fat += day["fat"]
        carbs += day["carbs"]

    yearly_calories_comp = calories_comparison(
        yearly_requirements["target_calories"], calories
    )
    months: dict[int, MonthlyMacroReport] = {}

    for month in range(1, 13):
        date = Date(target_date.year, month, 1)
        date_from, date_to = calculate_period(PeriodType.month, date)
        monthly_requirements = calculate_period_requirements(
            daily_requirements, date_from, date_to
        )

        monthly_calories = 0
        monthly_protein = 0
        monthly_fat = 0
        monthly_carbs = 0

        for date, day in yearly_consumption["period_report"].items():
            if date.month != month:
                continue
            monthly_calories += day["calories"]
            monthly_protein += day["protein"]
            monthly_fat += day["fat"]
            monthly_carbs += day["carbs"]

        monthly_calories_comp = calories_comparison(
            monthly_requirements["target_calories"], monthly_calories
        )
        months[month] = {
            "period": PeriodType.month,
            "date_from": date_from,
            "date_to": date_to,
            "requirements": monthly_requirements,
            "consumption": {
                "calories": monthly_calories,
                "protein": monthly_protein,
                "fat": monthly_fat,
                "carbs": monthly_carbs,
            },
            "calorie_balance": monthly_calories_comp,
        }
    return {
        "period": PeriodType.year,
        "date_from": yearly_consumption["date_from"],
        "date_to": yearly_consumption["date_to"],
        "requirements": yearly_requirements,
        "consumption": {
            "calories": calories,
            "protein": protein,
            "fat": fat,
            "carbs": carbs,
        },
        "calorie_balance": yearly_calories_comp,
        "months": months,
    }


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
