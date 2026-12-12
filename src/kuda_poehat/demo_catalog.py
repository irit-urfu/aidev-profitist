from kuda_poehat.catalog import Catalog
from kuda_poehat.catalog_dto import Destination as DestinationDTO
from kuda_poehat.search import Search
from kuda_poehat.search_dto import Flight as FlightDTO


def create_demo_records() -> tuple[list[DestinationDTO], list[FlightDTO]]:
    rows = (
        ("sheregesh", "Шерегеш", "Россия", "горы", 4500, 20000, "не нужна", "published"),
        ("tbilisi", "Тбилиси", "Грузия", "город", 4000, 35000, "не нужна", "published"),
        ("antalya", "Анталья", "Турция", "море", 5000, 40000, "не нужна", "published"),
        ("dubai", "Дубай", "ОАЭ", "море", 8000, 45000, "не нужна", "published"),
        ("denpasar", "Денпасар", "Индонезия", "море", 6000, 70000, "по прилёту", "published"),
        ("paris", "Париж", "Франция", "город", 10000, 60000, "нужна заранее", "published"),
        ("cairo", "Каир", "Египет", "город", 3000, None, "не нужна", "published"),
        ("istanbul", "Стамбул", "Турция", "город", 4000, 20000, "не нужна", "draft"),
        ("yerevan", "Ереван", "Армения", "город", 4000, 20000, "не нужна", "withdrawn"),
    )
    records = []
    flights = []
    for key, city, country, kind, daily, fare, visa, status in rows:
        records.append(DestinationDTO(key, city, country, kind, "Учебное направление",
                                      key + ".jpg", daily, visa, status))
        if fare is not None:
            flights.append(FlightDTO("Екатеринбург", key, fare))
    return records, flights


def create_demo_search() -> Search:
    records, flights = create_demo_records()
    return Search(Catalog(records), [record.id for record in records], flights)
