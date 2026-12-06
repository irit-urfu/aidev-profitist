from collections.abc import Iterable

from kuda_poehat.catalog_dto import Destination as DestinationDTO
from kuda_poehat.catalog_dto import DestinationCard as DestinationCardDTO


class CatalogNotFound(LookupError):
    pass


class Catalog:
    def __init__(self, records: Iterable[DestinationDTO]) -> None:
        self._records: dict[str, DestinationDTO] = {}
        for record in records:
            if not isinstance(record, DestinationDTO):
                raise ValueError("catalog record must be Destination")
            for field in ("id", "city", "country", "description", "photo"):
                value = getattr(record, field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{field}: non-empty text required")
            if type(record.holiday_type) is not str or record.holiday_type not in ("море", "горы", "город", "природа"):
                raise ValueError("holiday_type: unsupported value")
            if type(record.visa) is not str or record.visa not in ("не нужна", "по прилёту", "электронная", "нужна заранее"):
                raise ValueError("visa: unsupported value")
            if type(record.status) is not str or record.status not in ("published", "draft", "withdrawn"):
                raise ValueError("status: unsupported value")
            if type(record.daily_rub) is not int or record.daily_rub < 0:
                raise ValueError("daily_rub: non-negative integer required")
            if record.entry_conditions is not None and not isinstance(record.entry_conditions, str):
                raise ValueError("entry_conditions: text or None required")
            if record.id in self._records:
                raise ValueError(f"duplicate destination id: {record.id}")
            self._records[record.id] = record

    def get(self, destination_id: str) -> DestinationCardDTO:
        record = self._records.get(destination_id)
        if record is None or record.status == "draft":
            raise CatalogNotFound("Направление не найдено")
        return DestinationCardDTO(
            id=record.id,
            city=record.city,
            country=record.country,
            holiday_type=record.holiday_type,
            description=record.description,
            photo=record.photo,
            daily_rub=record.daily_rub,
            visa=record.visa,
            available=record.status == "published",
            entry_conditions=record.entry_conditions,
        )
