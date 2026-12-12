from dataclasses import asdict, replace
from datetime import date

from kuda_poehat.catalog import Catalog
from kuda_poehat.demo_catalog import create_demo_records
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

    def __init__(self):
        records, flights = create_demo_records()
        descriptions = {"antalya": "Город на Средиземном море с пляжами и старым центром",
                        "sheregesh": "Горный курорт с лесными склонами и снежными трассами",
                        "tbilisi": "Город на Куре со старинными кварталами и уютными дворами",
                        "dubai": "Город у Персидского залива с пляжами и современной архитектурой",
                        "denpasar": "Островное направление с пляжами и тропической природой",
                        "paris": "Город музеев, набережных и исторических улиц"}
        records = [replace(record, photo=f"/assets/{record.id if record.id in descriptions else 'sea'}.jpg",
                           description=descriptions.get(record.id, "Учебное направление"),
                           entry_conditions="Учебные данные") for record in records]
        self._catalog = Catalog(records)
        self._search = Search(self._catalog, [r.id for r in records], flights)
        travel = [(240, False), (320, False), (260, True), (300, True), (720, False), (480, False)]
        self._flight = {("Екатеринбург", record.id): {"duration_minutes": minutes, "direct": direct}
                        for record, (minutes, direct) in zip(records, travel)}
        temperatures = {
            "sheregesh": [-15, -12, -6, 2, 10, 17, 20, 17, 10, 2, -7, -13],
            "tbilisi": [4, 5, 9, 15, 20, 25, 28, 27, 22, 16, 10, 5],
            "antalya": [12, 13, 15, 18, 22, 26, 28, 28, 25, 21, 17, 13],
            "dubai": [20, 21, 24, 28, 32, 34, 36, 36, 33, 30, 25, 22],
            "denpasar": [27, 27, 28, 28, 28, 27, 27, 27, 27, 28, 28, 28],
            "paris": [5, 6, 9, 12, 16, 19, 21, 21, 17, 13, 8, 5],
        }
        self._climate = {}
        for record in records:
            values = temperatures.get(record.id, [15] * 12)
            rain = [80, 70, 55, 40, 25, 10, 2, 4, 15, 45, 60, 85] if record.id == "antalya" else [40] * 12
            self._climate[record.id] = tuple({"temperature_c": temperature, "precipitation_mm": precipitation}
                                              for temperature, precipitation in zip(values, rain))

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
