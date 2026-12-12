from dataclasses import replace

from kuda_poehat.demo_catalog import create_demo_records
from kuda_poehat.web import create_server
from kuda_poehat.web_dto import WebDataset as WebDatasetDTO
from kuda_poehat.web_service import WebService


def main() -> None:
    records, flights = create_demo_records()
    entries = tuple(replace(records[2], id=f"load-{i}", city=f"Город {i}") for i in range(200))
    fares = tuple(replace(flights[2], destination_id=record.id) for record in entries)
    data = WebDatasetDTO(entries, fares,
                         {("Екатеринбург", r.id): {"duration_minutes": 260, "direct": True} for r in entries},
                         {r.id: tuple({"temperature_c": 12, "precipitation_mm": 80} for _ in range(12)) for r in entries})
    with create_server(8000, WebService(data)) as server:
        print("load fixture: 200 published destinations; port 8000", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
