import unittest
from copy import deepcopy
from dataclasses import replace
from kuda_poehat.web_dto import WebDataset

from kuda_poehat.catalog import CatalogNotFound
from kuda_poehat.web_service import WebService, WebValidationError


class WebServiceTest(unittest.TestCase):
    def setUp(self):
        self.service = WebService()
        self.query = dict(city="Екатеринбург", departure="2027-01-30", return_date="2027-02-08",
                          travelers=2, budget_rub=300000, holiday_type="любой", visa_free=False,
                          today="2027-01-15", sort="price")

    def test_full_reference_and_budget(self):
        for budget, expected in [(300000, ["sheregesh", "tbilisi", "antalya", "dubai", "denpasar", "paris"]),
                                 (170000, ["sheregesh", "tbilisi", "antalya"]),
                                 (169999, ["sheregesh", "tbilisi"]), (1, [])]:
            with self.subTest(budget=budget):
                result = self.service.search({**self.query, "budget_rub": budget})
                self.assertEqual([r["card"]["id"] for r in result["results"]], expected)
                self.assertTrue(all(r["price"]["total_rub"] <= budget for r in result["results"]))
        result = self.service.search(self.query)["results"][2]
        self.assertEqual(result["price"]["total_rub"], 170000)
        self.assertEqual(result["climate"]["temperature_c"], 12)
        self.assertEqual(result["flight"], {"duration_minutes": 260, "direct": True})

    def test_sorts_and_filters(self):
        for sort, expected in [("weather", ["denpasar", "dubai", "antalya", "paris", "tbilisi", "sheregesh"]),
                               ("duration", ["sheregesh", "antalya", "dubai", "tbilisi", "paris", "denpasar"])]:
            self.assertEqual([r["card"]["id"] for r in self.service.search({**self.query, "sort": sort})["results"]], expected)
        self.assertEqual([r["card"]["id"] for r in self.service.search({**self.query, "holiday_type": "море", "visa_free": True})["results"]], ["antalya", "dubai"])
        self.assertEqual(self.service.search({**self.query, "city": "Москва"})["results"], [])

    def test_collects_all_errors_and_preserves_input(self):
        invalid = {**self.query, "city": "X", "departure": "2027-01-14", "return_date": "2027-01-13",
                   "travelers": 0, "budget_rub": 0, "holiday_type": "X", "visa_free": 1, "sort": "X"}
        original = deepcopy(invalid)
        with self.assertRaises(WebValidationError) as caught:
            self.service.search(invalid)
        self.assertEqual(set(caught.exception.errors), {"city", "departure", "return_date", "travelers", "budget_rub", "holiday_type", "visa_free", "sort"})
        self.assertEqual(invalid, original)

    def test_strict_types_dates_and_boundaries(self):
        for field, values in {"departure": ["", "20270130", "broken", None],
                              "today": ["", None], "return_date": ["2027-01-30", "2027-01-29"],
                              "travelers": [True, 1.5, "2", 11], "budget_rub": [True, 0, 1.5, "20"]}.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    with self.assertRaises(WebValidationError) as caught:
                        self.service.search({**self.query, field: value})
                    self.assertIn(field, caught.exception.errors)
        for travelers in [1, 10]:
            self.service.search({**self.query, "travelers": travelers, "departure": self.query["today"], "budget_rub": 1})
        for value in [None, [], "query", 7]:
            with self.assertRaises(WebValidationError):
                self.service.search(value)

    def test_card_climate_and_price_unchanged(self):
        jan = self.service.detail("antalya", 1, self.query)
        july = self.service.detail("antalya", 7, self.query)
        self.assertEqual(jan["climate"], {"temperature_c": 12, "precipitation_mm": 80})
        self.assertEqual(july["climate"], {"temperature_c": 28, "precipitation_mm": 2})
        self.assertEqual(jan["price"], july["price"])
        self.assertEqual(jan["price"]["flights_rub"], 80000)
        self.assertEqual(jan["price"]["living_rub"], 90000)
        self.assertEqual(jan["card"]["entry_conditions"], "Учебные данные")
        self.assertTrue(jan["card"]["photo"].startswith("/assets/"))
        self.assertEqual(self.service.detail("antalya", 2, self.query)["month"], 2)

    def test_direct_withdrawn_missing_and_month_errors(self):
        self.assertIsNone(self.service.detail("antalya", 1)["price"])
        withdrawn = self.service.detail("yerevan", 1, self.query)
        self.assertFalse(withdrawn["card"]["available"])
        self.assertIsNone(withdrawn["price"])
        for key in ["istanbul", "missing"]:
            with self.assertRaises(CatalogNotFound):
                self.service.detail(key, 1)
        for month in [0, 13, True, "7"]:
            with self.assertRaises(WebValidationError):
                self.service.detail("antalya", month)
        with self.assertRaises(WebValidationError):
            self.service.detail("antalya", 1, {**self.query, "budget_rub": 1})

    def test_prepared_catalog_with_200_published_destinations(self):
        from kuda_poehat.demo_catalog import create_demo_records
        records, flights = create_demo_records()
        entries = tuple(replace(records[2], id=f"sample-{i}", city=f"Город {i}") for i in range(200))
        fares = tuple(replace(flights[2], destination_id=r.id) for r in entries)
        data = WebDataset(entries, fares,
                          {("Екатеринбург", r.id): {"duration_minutes": 260, "direct": True} for r in entries},
                          {r.id: tuple({"temperature_c": 12, "precipitation_mm": 80} for _ in range(12)) for r in entries})
        service = WebService(data)
        self.assertEqual(len(service.search(self.query)["results"]), 200)
        self.assertEqual(service.detail("sample-199", 7, self.query)["price"]["total_rub"], 170000)

    def test_weather_duration_ties_use_price_then_city(self):
        from kuda_poehat.demo_catalog import create_demo_records
        records, flights = create_demo_records()
        entries = tuple(replace(records[2], id=key, city=city)
                        for key, city in [("a", "Ялта"), ("b", "Томск"), ("c", "Анапа")])
        fares = tuple(replace(flights[2], destination_id=r.id, flight_rub=fare)
                      for r, fare in zip(entries, [40000, 30000, 40000]))
        data = WebDataset(entries, fares,
                          {("Екатеринбург", r.id): {"duration_minutes": 260, "direct": True} for r in entries},
                          {r.id: tuple({"temperature_c": 12, "precipitation_mm": 80} for _ in range(12)) for r in entries})
        for sort in ["price", "weather", "duration"]:
            with self.subTest(sort=sort):
                self.assertEqual([r["card"]["id"] for r in WebService(data).search({**self.query, "sort": sort})["results"]], ["b", "c", "a"])
