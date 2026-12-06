from dataclasses import dataclass
from datetime import date

from kuda_poehat.catalog_dto import DestinationCard
from kuda_poehat.pricing_dto import PriceBreakdown


@dataclass(frozen=True, slots=True)
class Flight:
    city: str
    destination_id: str
    flight_rub: int


@dataclass(frozen=True, slots=True)
class SearchRequest:
    city: str
    departure: date
    return_date: date
    travelers: int
    budget_rub: int
    holiday_type: str = "любой"
    visa_free: bool = False


@dataclass(frozen=True, slots=True)
class SearchResult:
    card: DestinationCard
    price: PriceBreakdown
