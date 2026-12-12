from dataclasses import asdict
from datetime import date

from kuda_poehat.catalog import Catalog
from kuda_poehat.web_data import create_web_dataset
from kuda_poehat.web_dto import WebDataset as WebDatasetDTO
from kuda_poehat.search import Search
from kuda_poehat.search_dto import SearchRequest as SearchRequestDTO


class WebValidationError(ValueError):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__(f"web request validation: {errors}")


class WebService:
    _CITIES = ("Москва", "Санкт-Петербург", "Новосибирск", "Екатеринбург", "Казань",
               "Нижний Новгород", "Челябинск", "Красноярск", "Самара", "Уфа")
    _TYPES = ("любой", "море", "горы", "город", "природа")

    def __init__(self, dataset: WebDatasetDTO | None = None):
        data = dataset if dataset is not None else create_web_dataset()
        self._catalog = Catalog(data.records)
        self._search = Search(self._catalog, [r.id for r in data.records], data.flights)
        self._flight = {key: dict(value) for key, value in data.flight_info.items()}
        self._climate = {key: tuple(dict(value) for value in values) for key, values in data.climate.items()}
        for record in data.records:
            months = self._climate.get(record.id, ())
            if len(months) != 12:
                raise ValueError(f"climate: twelve months required for {record.id}")
            for month in months:
                if type(month.get("temperature_c")) not in (int, float) or type(month.get("precipitation_mm")) not in (int, float) or month["precipitation_mm"] < 0:
                    raise ValueError(f"climate: invalid values for {record.id}")
        for flight in data.flights:
            info = self._flight.get((flight.city, flight.destination_id))
            if info is None or type(info.get("duration_minutes")) is not int or info["duration_minutes"] <= 0 or type(info.get("direct")) is not bool:
                raise ValueError(f"flight: missing or invalid travel data for {flight.destination_id}")

    def search(self, query: dict) -> dict:
        request = self._validate(query)
        sort = query.get("sort", "price")
        results = []
        for result in self._search.find(request):
            results.append({"card": asdict(result.card), "price": asdict(result.price),
                            "climate": dict(self._climate[result.card.id][request.departure.month - 1]),
                            "flight": dict(self._flight[(request.city, result.card.id)])})
        if sort != "price":
            comfortable = {"море": 28, "горы": 18, "город": 22, "природа": 22}
            results.sort(key=lambda result: (
                abs(result["climate"]["temperature_c"] - comfortable[result["card"]["holiday_type"]])
                if sort == "weather" else result["flight"]["duration_minutes"],
                result["price"]["total_rub"], result["card"]["city"].casefold().replace("ё", "е"),
                result["card"]["city"].casefold(), result["card"]["id"],
            ))
        return {"results": results, "query": dict(query), "sort": sort}

    def detail(self, destination_id: str, month: int, query: dict | None = None) -> dict:
        if type(month) is not int or not 1 <= month <= 12:
            raise WebValidationError({"month": "Выберите месяц от 1 до 12"})
        card = self._catalog.get(destination_id)
        price = None
        if query is not None and card.available:
            result = next((r for r in self.search(query)["results"] if r["card"]["id"] == destination_id), None)
            if result is None:
                raise WebValidationError({"query": "Направление отсутствует в результатах подбора"})
            price = result["price"]
        return {"card": asdict(card), "month": month,
                "climate": dict(self._climate[destination_id][month - 1]), "price": price}

    def _validate(self, query: dict) -> SearchRequestDTO:
        if not isinstance(query, dict):
            raise WebValidationError({"query": "Ожидается объект запроса"})
        errors = {}
        if query.get("city") not in self._CITIES:
            errors["city"] = "Выберите город из списка"
        if query.get("holiday_type", "любой") not in self._TYPES:
            errors["holiday_type"] = "Выберите тип отдыха из списка"
        if type(query.get("visa_free", False)) is not bool:
            errors["visa_free"] = "Выберите значение фильтра"
        if query.get("sort", "price") not in ("price", "weather", "duration"):
            errors["sort"] = "Выберите сортировку из списка"
        dates = {}
        for field in ("today", "departure", "return_date"):
            value = query.get(field)
            try:
                parsed = date.fromisoformat(value)
                if parsed.isoformat() != value:
                    raise ValueError("noncanonical date")
                dates[field] = parsed
            except (TypeError, ValueError):
                errors[field] = "Заполните поле" if value in (None, "") else "Укажите дату в формате ГГГГ-ММ-ДД"
        if "departure" in dates and "today" in dates and dates["departure"] < dates["today"]:
            errors["departure"] = "Дата вылета не может быть раньше сегодняшней"
        if "return_date" in dates and "departure" in dates and dates["return_date"] <= dates["departure"]:
            errors["return_date"] = "Дата возвращения должна быть позже даты вылета"
        for field, minimum, maximum, message in (
            ("travelers", 1, 10, "Укажите целое число от 1 до 10"),
            ("budget_rub", 1, None, "Укажите целую сумму больше нуля"),
        ):
            value = query.get(field)
            if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
                errors[field] = "Заполните поле" if value in (None, "") else message
        if errors:
            raise WebValidationError(errors)
        return SearchRequestDTO(query["city"], dates["departure"], dates["return_date"],
                                query["travelers"], query["budget_rub"],
                                query.get("holiday_type", "любой"), query.get("visa_free", False))
