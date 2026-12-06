import unittest
from dataclasses import FrozenInstanceError, replace
from datetime import date

from kuda_poehat.catalog import Catalog, CatalogNotFound
from kuda_poehat.catalog_dto import Destination, DestinationCard
from kuda_poehat.pricing import Pricing
from kuda_poehat.pricing_dto import PricingRequest


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.antalya = Destination(
            "antalya", "Анталья", "Турция", "море",
            "Город на Средиземном море", "antalya.jpg", 5000,
            "не нужна", "published", "Учебные данные",
        )

    def test_published_card_preserves_all_fields(self):
        self.assertEqual(
            Catalog([self.antalya]).get("antalya"),
            DestinationCard(
                "antalya", "Анталья", "Турция", "море",
                "Город на Средиземном море", "antalya.jpg", 5000,
                "не нужна", True, "Учебные данные",
            ),
        )

    def test_withdrawn_card(self):
        record = replace(self.antalya, id="yerevan", city="Ереван",
                         country="Армения", status="withdrawn")
        card = Catalog([record]).get("yerevan")
        self.assertEqual((card.city, card.country, card.description),
                         ("Ереван", "Армения", record.description))
        self.assertIs(card.available, False)

    def test_draft_and_unknown_are_indistinguishable(self):
        catalog = Catalog([replace(self.antalya, status="draft")])
        errors = []
        for key in ["antalya", "missing"]:
            with self.assertRaises(CatalogNotFound) as raised:
                catalog.get(key)
            errors.append(str(raised.exception))
            self.assertIsInstance(raised.exception, LookupError)
        self.assertEqual(errors, ["Направление не найдено"] * 2)

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            Catalog([self.antalya, replace(self.antalya, city="Другой город")])

    def test_source_list_is_snapshotted(self):
        source = [self.antalya]
        catalog = Catalog(source)
        source.clear()
        self.assertEqual(catalog.get("antalya").city, "Анталья")

    def test_card_is_immutable(self):
        card = Catalog([self.antalya]).get("antalya")
        with self.assertRaises(FrozenInstanceError):
            card.daily_rub = 1

    def test_invalid_records(self):
        cases = [
            {"status": "unknown"}, {"id": ""}, {"city": " "},
            {"country": None}, {"holiday_type": "other"}, {"visa": "other"},
            {"description": ""}, {"photo": ""},
            {"daily_rub": -1}, {"daily_rub": True}, {"daily_rub": 1.5},
            {"entry_conditions": 42},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                record = replace(self.antalya, **changes)
                with self.assertRaises(ValueError):
                    Catalog([record])

    def test_empty_catalog(self):
        with self.assertRaises(CatalogNotFound):
            Catalog([]).get("antalya")

    def test_optional_conditions(self):
        card = Catalog([replace(self.antalya, entry_conditions=None)]).get("antalya")
        self.assertIsNone(card.entry_conditions)

    def test_catalog_price_integrates_with_pricing(self):
        card = Catalog([self.antalya]).get("antalya")
        result = Pricing().calculate(PricingRequest(
            date(2027, 1, 30), date(2027, 2, 8), 2, 40000,
            card.daily_rub, 170000,
        ))
        self.assertEqual((result.flights_rub, result.living_rub, result.total_rub),
                         (80000, 90000, 170000))

    def test_default_conditions_and_repeat_with_iterator(self):
        record = Destination("free", "Город", "Страна", "город",
                             "Описание", "photo.jpg", 0, "не нужна", "published")
        catalog = Catalog(iter([record]))
        card = catalog.get("free")
        self.assertEqual(card, catalog.get("free"))
        self.assertIsNone(card.entry_conditions)
        self.assertEqual(card.daily_rub, 0)
        self.assertIs(card.available, True)

    def test_withdrawn_preserves_complete_content(self):
        card = Catalog([replace(self.antalya, status="withdrawn")]).get("antalya")
        published = Catalog([self.antalya]).get("antalya")
        self.assertEqual(card, replace(published, available=False))

    def test_enum_fields_reject_comparison_objects(self):
        class MatchesAnything:
            def __eq__(self, other):
                return True

        for field in ("status", "visa", "holiday_type"):
            record = replace(self.antalya, **{field: MatchesAnything()})
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    Catalog([record])
