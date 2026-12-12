from dataclasses import replace
from kuda_poehat.demo_catalog import create_demo_records
from kuda_poehat.web_dto import WebDataset as WebDatasetDTO


def create_web_dataset() -> WebDatasetDTO:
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
    travel = [(240, False), (320, False), (260, True), (300, True), (720, False), (480, False)]
    flight_info = {("Екатеринбург", record.id): {"duration_minutes": travel[index % len(travel)][0], "direct": travel[index % len(travel)][1]}
                   for index, record in enumerate(records)}
    temperatures = {
        "sheregesh": [-15, -12, -6, 2, 10, 17, 20, 17, 10, 2, -7, -13],
        "tbilisi": [4, 5, 9, 15, 20, 25, 28, 27, 22, 16, 10, 5],
        "antalya": [12, 13, 15, 18, 22, 26, 28, 28, 25, 21, 17, 13],
        "dubai": [20, 21, 24, 28, 32, 34, 36, 36, 33, 30, 25, 22],
        "denpasar": [27, 27, 28, 28, 28, 27, 27, 27, 27, 28, 28, 28],
        "paris": [5, 6, 9, 12, 16, 19, 21, 21, 17, 13, 8, 5],
    }
    climate = {}
    for record in records:
        values = temperatures.get(record.id, [15] * 12)
        rain = [80, 70, 55, 40, 25, 10, 2, 4, 15, 45, 60, 85] if record.id == "antalya" else [40] * 12
        climate[record.id] = tuple({"temperature_c": temperature, "precipitation_mm": precipitation}
                                          for temperature, precipitation in zip(values, rain))
    return WebDatasetDTO(tuple(records), tuple(flights), flight_info, climate)
