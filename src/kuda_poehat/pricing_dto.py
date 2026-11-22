from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class PricingRequest:
    departure: date
    return_date: date
    travelers: int
    flight_rub: int
    daily_rub: int
    budget_rub: int


@dataclass(frozen=True, slots=True)
class PriceBreakdown:
    days: int
    flights_rub: int
    living_rub: int
    total_rub: int
    within_budget: bool
