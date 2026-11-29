import unittest
from dataclasses import replace
from datetime import date, datetime

from kuda_poehat.pricing import Pricing, PricingError
from kuda_poehat.pricing_dto import PriceBreakdown, PricingRequest


class PricingTest(unittest.TestCase):
    def setUp(self):
        self.request = PricingRequest(
            departure=date(2027, 1, 30),
            return_date=date(2027, 2, 8),
            travelers=2,
            flight_rub=40000,
            daily_rub=5000,
            budget_rub=170000,
        )
        self.pricing = Pricing()

    def test_reference_breakdown(self):
        self.assertEqual(
            self.pricing.calculate(self.request),
            PriceBreakdown(9, 80000, 90000, 170000, True),
        )

    def test_budget_boundaries(self):
        for budget, expected in [(169999, False), (170000, True), (170001, True)]:
            with self.subTest(budget=budget):
                result = self.pricing.calculate(replace(self.request, budget_rub=budget))
                self.assertEqual(result.total_rub, 170000)
                self.assertEqual(result.within_budget, expected)

    def test_calendar_boundaries_and_people(self):
        cases = [
            (date(2027, 1, 30), date(2027, 1, 31), 1, 1, 45000),
            (date(2027, 1, 30), date(2027, 2, 8), 10, 9, 850000),
            (date(2028, 2, 28), date(2028, 3, 1), 2, 2, 100000),
            (date(2027, 12, 31), date(2028, 1, 1), 2, 1, 90000),
        ]
        for start, end, people, days, total in cases:
            with self.subTest(start=start, end=end, people=people):
                result = self.pricing.calculate(
                    replace(self.request, departure=start, return_date=end, travelers=people)
                )
                self.assertEqual((result.days, result.total_rub), (days, total))

    def test_zero_catalog_prices(self):
        result = self.pricing.calculate(replace(self.request, flight_rub=0, daily_rub=0))
        self.assertEqual(result, PriceBreakdown(9, 0, 0, 0, True))

    def test_large_integer_prices_are_exact(self):
        result = self.pricing.calculate(
            replace(self.request, flight_rub=10**18, daily_rub=10**18, budget_rub=20 * 10**18)
        )
        self.assertEqual(result, PriceBreakdown(9, 2 * 10**18, 18 * 10**18, 20 * 10**18, True))

    def test_invalid_dates(self):
        for end in [date(2027, 1, 30), date(2027, 1, 29)]:
            with self.subTest(end=end):
                with self.assertRaises(PricingError) as raised:
                    self.pricing.calculate(replace(self.request, return_date=end))
                self.assertEqual((raised.exception.field, raised.exception.code), ("return_date", "invalid_dates"))

    def test_strict_date_types(self):
        for field in ["departure", "return_date"]:
            for value in ["2027-01-30", None, datetime(2027, 1, 30)]:
                with self.subTest(field=field, value=value):
                    with self.assertRaises(PricingError) as raised:
                        self.pricing.calculate(replace(self.request, **{field: value}))
                    self.assertEqual((raised.exception.field, raised.exception.code), (field, "invalid_type"))

    def test_strict_numeric_types(self):
        for field in ["travelers", "flight_rub", "daily_rub", "budget_rub"]:
            for value in [True, False, 2.0, "2", None]:
                with self.subTest(field=field, value=value):
                    with self.assertRaises(PricingError) as raised:
                        self.pricing.calculate(replace(self.request, **{field: value}))
                    self.assertEqual((raised.exception.field, raised.exception.code), (field, "invalid_type"))

    def test_numeric_ranges(self):
        for field, value in [
            ("travelers", 0), ("travelers", 11),
            ("flight_rub", -1), ("daily_rub", -1),
            ("budget_rub", 0), ("budget_rub", -1),
        ]:
            with self.subTest(field=field, value=value):
                with self.assertRaises(PricingError) as raised:
                    self.pricing.calculate(replace(self.request, **{field: value}))
                self.assertEqual((raised.exception.field, raised.exception.code), (field, "out_of_range"))

    def test_repeat_does_not_mutate_request(self):
        before = replace(self.request)
        self.assertEqual(self.pricing.calculate(self.request), self.pricing.calculate(self.request))
        self.assertEqual(before, self.request)

    def test_error_order(self):
        with self.assertRaises(PricingError) as raised:
            self.pricing.calculate(replace(self.request, departure=None, travelers=0))
        self.assertEqual((raised.exception.field, raised.exception.code), ("departure", "invalid_type"))

    def test_minimum_budget_and_output_types(self):
        result = self.pricing.calculate(
            replace(self.request, budget_rub=1, flight_rub=0, daily_rub=0)
        )
        self.assertEqual(result.total_rub, 0)
        self.assertIs(result.within_budget, True)
        for field in ["days", "flights_rub", "living_rub", "total_rub"]:
            self.assertIs(type(getattr(result, field)), int)

    def test_validation_precedence(self):
        cases = [
            ({"return_date": self.request.departure, "travelers": 0}, "return_date", "invalid_dates"),
            ({"return_date": None, "flight_rub": -1}, "return_date", "invalid_type"),
            ({"travelers": 0, "flight_rub": -1}, "travelers", "out_of_range"),
            ({"flight_rub": -1, "daily_rub": -1}, "flight_rub", "out_of_range"),
            ({"daily_rub": -1, "budget_rub": 0}, "daily_rub", "out_of_range"),
        ]
        for changes, field, code in cases:
            with self.subTest(changes=changes):
                with self.assertRaises(PricingError) as raised:
                    self.pricing.calculate(replace(self.request, **changes))
                self.assertIsInstance(raised.exception, ValueError)
                self.assertEqual((raised.exception.field, raised.exception.code), (field, code))
                self.assertIn(field, str(raised.exception))
                self.assertIn(code, str(raised.exception))

    def test_budget_exceeded_flag_is_bool(self):
        self.assertIs(
            self.pricing.calculate(replace(self.request, budget_rub=1)).within_budget,
            False,
        )
