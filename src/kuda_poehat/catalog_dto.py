from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Destination:
    id: str
    city: str
    country: str
    holiday_type: str
    description: str
    photo: str
    daily_rub: int
    visa: str
    status: str
    entry_conditions: str | None = None


@dataclass(frozen=True, slots=True)
class DestinationCard:
    id: str
    city: str
    country: str
    holiday_type: str
    description: str
    photo: str
    daily_rub: int
    visa: str
    available: bool
    entry_conditions: str | None = None
