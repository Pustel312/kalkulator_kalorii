from calendar import monthrange
from datetime import date as Date
from datetime import timedelta

from src.enums import PeriodType

weekdays_list = [
    "poniedziałek",
    "wtorek",
    "środa",
    "czwartek",
    "piątek",
    "sobota",
    "niedziela",
]

months_list = [
    "styczeń",
    "luty",
    "marzec",
    "kwiecień",
    "maj",
    "czerwiec",
    "lipiec",
    "sierpień",
    "wrzesień",
    "październik",
    "listopad",
    "grudzień",
]


def calculate_period(
    period: PeriodType, reference_date: Date | None = None
) -> tuple[Date, Date]:
    if not isinstance(
        period, PeriodType
    ):  # sprawdza czy argument period jest wartoscia klasy PeriodType
        raise TypeError("Invalid period type")
    if reference_date is None:
        reference_date = Date.today()

    date_from = reference_date
    date_to = reference_date

    if period == PeriodType.week:
        date_from = reference_date - timedelta(days=reference_date.weekday())
        date_to = date_from + timedelta(days=6)

    elif period == PeriodType.month:
        date_from = Date(
            reference_date.year, reference_date.month, 1
        )  # pierwszy dzien biezacego miesiaca
        last_day = monthrange(reference_date.year, reference_date.month)[1]
        date_to = Date(reference_date.year, reference_date.month, last_day)

    elif period == PeriodType.year:
        date_from = Date(reference_date.year, 1, 1)
        date_to = Date(reference_date.year, 12, 31)

    return date_from, date_to


def calculate_days(date_from: Date, date_to: Date) -> int:
    days = (date_to - date_from).days + 1
    return days


def fill_missing_consumption_days(date_from: Date, date_to: Date, report: dict):
    """
    funkcja uzupełnia dni, które nie posiadają żadnych logów o dane do raportów.
    """
    days = calculate_days(date_from, date_to)
    daily_consumption = {}
    for i in range(days):
        current_date = date_from + timedelta(days=i)
        if current_date in report:
            daily_consumption[current_date] = report[current_date]
            continue
        daily_consumption[current_date] = {
            "calories": 0,
            "protein": 0,
            "fat": 0,
            "carbs": 0,
            "log_count": 0,
        }
    return daily_consumption
