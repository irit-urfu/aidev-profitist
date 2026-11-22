from datetime import date

from kuda_poehat.pricing_dto import PriceBreakdown as PriceBreakdownDTO
from kuda_poehat.pricing_dto import PricingRequest as PricingRequestDTO


class PricingError(ValueError):
    def __init__(self, field: str, code: str) -> None:
        self.field = field
        self.code = code
        super().__init__(f"{field}: {code}")


class Pricing:
    def calculate(self, request: PricingRequestDTO) -> PriceBreakdownDTO:
        if not isinstance(request, PricingRequestDTO):
            raise TypeError("request must be PricingRequest")

        for field in ("departure", "return_date"):
            if type(getattr(request, field)) is not date:
                raise PricingError(field, "invalid_type")

        days = (request.return_date - request.departure).days
        if days <= 0:
            raise PricingError("return_date", "invalid_dates")

        limits = (
            ("travelers", 1, 10),
            ("flight_rub", 0, None),
            ("daily_rub", 0, None),
            ("budget_rub", 1, None),
        )
        for field, minimum, maximum in limits:
            value = getattr(request, field)
            if type(value) is not int:
                raise PricingError(field, "invalid_type")
            if value < minimum or (maximum is not None and value > maximum):
                raise PricingError(field, "out_of_range")

        flights = request.flight_rub * request.travelers
        living = request.daily_rub * days * request.travelers
        total = flights + living
        return PriceBreakdownDTO(days, flights, living, total, total <= request.budget_rub)
