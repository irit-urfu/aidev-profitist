from collections.abc import Iterable

from kuda_poehat.catalog import Catalog, CatalogNotFound
from kuda_poehat.pricing import Pricing
from kuda_poehat.pricing_dto import PricingRequest as PricingRequestDTO
from kuda_poehat.search_dto import Flight as FlightDTO
from kuda_poehat.search_dto import SearchRequest as SearchRequestDTO
from kuda_poehat.search_dto import SearchResult as SearchResultDTO


class SearchError(ValueError):
    pass


class Search:
    def __init__(self, catalog: Catalog, destination_ids: Iterable[str], flights: Iterable[FlightDTO]):
        self._catalog = catalog
        self._ids = tuple(destination_ids)
        if len(set(self._ids)) != len(self._ids):
            raise ValueError("duplicate destination id")
        self._flights = {}
        for flight in flights:
            if not isinstance(flight, FlightDTO):
                raise ValueError("flight must be Flight")
            if not isinstance(flight.city, str) or not flight.city.strip():
                raise ValueError("city: non-empty text required")
            if not isinstance(flight.destination_id, str) or not flight.destination_id.strip():
                raise ValueError("destination_id: non-empty text required")
            if type(flight.flight_rub) is not int or flight.flight_rub < 0:
                raise ValueError("flight_rub: non-negative integer required")
            key = (flight.city, flight.destination_id)
            if key in self._flights:
                raise ValueError("duplicate flight")
            self._flights[key] = flight.flight_rub
        self._pricing = Pricing()

    def find(self, request: SearchRequestDTO) -> tuple[SearchResultDTO, ...]:
        cities = ("Москва", "Санкт-Петербург", "Новосибирск", "Екатеринбург", "Казань",
                  "Нижний Новгород", "Челябинск", "Красноярск", "Самара", "Уфа")
        if type(request.city) is not str or request.city not in cities:
            raise SearchError("city: unsupported city")
        if type(request.holiday_type) is not str or request.holiday_type not in ("любой", "море", "горы", "город", "природа"):
            raise SearchError("holiday_type: unsupported value")
        if type(request.visa_free) is not bool:
            raise SearchError("visa_free: boolean required")
        pricing_request = PricingRequestDTO(request.departure, request.return_date,
                                            request.travelers, 0, 0, request.budget_rub)
        self._pricing.calculate(pricing_request)
        results = []
        for destination_id in self._ids:
            fare = self._flights.get((request.city, destination_id))
            if fare is None:
                continue
            try:
                card = self._catalog.get(destination_id)
            except CatalogNotFound:
                continue
            if not card.available:
                continue
            if request.holiday_type != "любой" and card.holiday_type != request.holiday_type:
                continue
            if request.visa_free and card.visa != "не нужна":
                continue
            price = self._pricing.calculate(PricingRequestDTO(
                request.departure, request.return_date, request.travelers,
                fare, card.daily_rub, request.budget_rub,
            ))
            if price.within_budget:
                results.append(SearchResultDTO(card, price))
        return tuple(sorted(results, key=lambda result: (
            result.price.total_rub, result.card.city.casefold().replace("ё", "е"),
            result.card.city.casefold(), result.card.id,
        )))
