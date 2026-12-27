from datetime import date as Date
from typing import TypedDict

from src.enums import PeriodType


class Consumption(TypedDict):
    calories: float
    protein: float
    fat: float
    carbs: float


class PeriodConsumption(TypedDict):
    period: PeriodType
    date_from: Date
    date_to: Date
    period_report: dict[Date, Consumption]


class Requirements(TypedDict):
    target_calories: int
    protein_min: int
    protein_max: int
    fat_min: int
    fat_max: int
    carbs_min: int
    carbs_max: int


class DailyRequirements(Requirements):
    bmr: int
    tdee: int


class CalorieBalance(TypedDict):
    remaining_calories: int
    exceeded_calories: int
    percentage_calories: int


class DailyMacroReport(TypedDict):
    period: PeriodType
    date_from: Date
    date_to: Date
    requirements: Requirements
    consumption: Consumption
    calorie_balance: CalorieBalance


class WeeklyMacroReport(DailyMacroReport):
    days: dict[Date, DailyMacroReport]


class MonthlyMacroReport(DailyMacroReport):
    days: dict[Date, DailyMacroReport]


class YearlyMacroReport(DailyMacroReport):
    months: dict[int, DailyMacroReport]
