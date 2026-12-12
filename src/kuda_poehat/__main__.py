import argparse
from datetime import date

from kuda_poehat.demo_catalog import create_demo_search
from kuda_poehat.pricing import PricingError
from kuda_poehat.search import SearchError
from kuda_poehat.search_dto import SearchRequest as SearchRequestDTO


def _parse_date(value: str) -> date:
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("expected YYYY-MM-DD")
    return parsed


def main() -> None:
    parser = argparse.ArgumentParser(description="Подбор направления на учебном каталоге")
    parser.add_argument("--city", required=True)
    parser.add_argument("--departure", required=True, type=_parse_date)
    parser.add_argument("--return-date", required=True, type=_parse_date)
    parser.add_argument("--travelers", required=True, type=int)
    parser.add_argument("--budget", required=True, type=int)
    parser.add_argument("--holiday", default="любой",
                        choices=("любой", "море", "горы", "город", "природа"))
    parser.add_argument("--visa-free", action="store_true")
    args = parser.parse_args()
    request = SearchRequestDTO(args.city, args.departure, args.return_date,
                               args.travelers, args.budget, args.holiday, args.visa_free)
    try:
        results = create_demo_search().find(request)
    except (PricingError, SearchError) as error:
        parser.error(str(error))
    if not results:
        print("Ничего не нашлось — попробуйте увеличить бюджет или выбрать тип отдыха „любой“")
    for result in results:
        print(f"{result.card.city} — {result.price.total_rub} ₽")


if __name__ == "__main__":
    main()
