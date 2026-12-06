import unittest
from dataclasses import replace
from datetime import date

from kuda_poehat.demo_catalog import create_demo_search
from kuda_poehat.catalog import Catalog
from kuda_poehat.catalog_dto import Destination
from kuda_poehat.pricing import PricingError
from kuda_poehat.search import Search, SearchError
from kuda_poehat.search_dto import Flight, SearchRequest


class SearchTest(unittest.TestCase):
    def setUp(self):
        names = ["Шерегеш", "Тбилиси", "Анталья", "Дубай", "Денпасар", "Париж"]
        costs = [4500, 4000, 5000, 8000, 6000, 10000]
        fares = [20000, 35000, 40000, 45000, 70000, 60000]
        types = ["горы", "город", "море", "море", "море", "город"]
        visas = ["не нужна"] * 4 + ["по прилёту", "нужна заранее"]
        self.records = [
            Destination(str(i), name, "Страна", kind, "Описание", "photo.jpg",
                        cost, visa, "published")
            for i, (name, cost, kind, visa) in enumerate(zip(names, costs, types, visas))
        ]
        self.flights = [Flight("Екатеринбург", str(i), fare) for i, fare in enumerate(fares)]
        self.request = SearchRequest("Екатеринбург", date(2027, 1, 30), date(2027, 2, 8), 2, 300000)

    def service(self, records=None, flights=None):
        records = self.records if records is None else records
        return Search(Catalog(records), [r.id for r in records],
                      self.flights if flights is None else flights)

    def test_reference_and_budget_boundaries(self):
        service = self.service()
        results = service.find(self.request)
        self.assertEqual([r.price.total_rub for r in results],
                         [121000, 142000, 170000, 234000, 248000, 300000])
        for budget, names in [(170000, ["Шерегеш", "Тбилиси", "Анталья"]),
                              (169999, ["Шерегеш", "Тбилиси"]), (1, [])]:
            with self.subTest(budget=budget):
                self.assertEqual([r.card.city for r in service.find(replace(self.request, budget_rub=budget))], names)

    def test_filters_and_unavailable_records(self):
        service = self.service()
        self.assertEqual([r.card.city for r in service.find(replace(self.request, holiday_type="море"))],
                         ["Анталья", "Дубай", "Денпасар"])
        self.assertEqual([r.card.city for r in service.find(replace(self.request, visa_free=True))],
                         ["Шерегеш", "Тбилиси", "Анталья", "Дубай"])
        records = [replace(self.records[0], status="draft"),
                   replace(self.records[1], status="withdrawn"), self.records[2]]
        self.assertEqual(self.service(records, []).find(self.request), ())
        self.assertEqual([r.card.city for r in self.service(records).find(self.request)], ["Анталья"])

    def test_equal_prices_use_russian_city_order(self):
        records = [replace(self.records[0], id=str(i), city=name)
                   for i, name in enumerate(["Енисейск", "Ёлкино", "Елец"])]
        flights = [Flight("Екатеринбург", r.id, 20000) for r in records]
        self.assertEqual([r.card.city for r in self.service(records, flights).find(self.request)],
                         ["Елец", "Ёлкино", "Енисейск"])

    def test_invalid_request_on_empty_catalog(self):
        service = self.service([], [])
        for field, value in [("city", "Неизвестно"), ("holiday_type", "сафари"), ("visa_free", 1)]:
            with self.subTest(field=field):
                with self.assertRaises(SearchError):
                    service.find(replace(self.request, **{field: value}))
        with self.assertRaises(PricingError):
            service.find(replace(self.request, travelers=0))

    def test_invalid_and_duplicate_flights(self):
        for flights in [[self.flights[0], self.flights[0]], [replace(self.flights[0], flight_rub=-1)],
                        [replace(self.flights[0], flight_rub=True)]]:
            with self.subTest(flights=flights):
                with self.assertRaises(ValueError):
                    self.service(flights=flights)

    def test_shared_demo_excludes_missing_fare_and_unavailable(self):
        results = create_demo_search().find(self.request)
        self.assertEqual([r.card.id for r in results],
                         ["sheregesh", "tbilisi", "antalya", "dubai", "denpasar", "paris"])
        self.assertEqual([r.price.total_rub for r in results],
                         [121000, 142000, 170000, 234000, 248000, 300000])

    def test_equal_names_use_original_name_and_id(self):
        records = [replace(self.records[0], id=key, city=name)
                   for key, name in [("z", "Ёлкино"), ("b", "Елкино"), ("a", "Елкино")]]
        flights = [Flight("Екатеринбург", r.id, 20000) for r in records]
        self.assertEqual([r.card.id for r in self.service(records, flights).find(self.request)],
                         ["a", "b", "z"])

    def test_pricing_errors_survive_empty_catalog(self):
        for changes in [{"budget_rub": 0}, {"travelers": 11},
                        {"return_date": self.request.departure}, {"departure": "2027-01-30"}]:
            with self.subTest(changes=changes):
                with self.assertRaises(PricingError):
                    self.service([], []).find(replace(self.request, **changes))
