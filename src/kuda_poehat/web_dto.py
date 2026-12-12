from dataclasses import dataclass
from kuda_poehat.catalog_dto import Destination
from kuda_poehat.search_dto import Flight


@dataclass(frozen=True, slots=True)
class WebDataset:
    records: tuple[Destination, ...]
    flights: tuple[Flight, ...]
    flight_info: dict
    climate: dict
