from collections.abc import Iterable

from kuda_poehat.catalog_dto import Destination as DestinationDTO
from kuda_poehat.catalog_dto import DestinationCard as DestinationCardDTO


class CatalogNotFound(LookupError):
    pass


class Catalog:
    def __init__(self, records: Iterable[DestinationDTO]) -> None:
        raise NotImplementedError("catalog snapshot is not implemented")

    def get(self, destination_id: str) -> DestinationCardDTO:
        raise NotImplementedError("catalog lookup is not implemented")
