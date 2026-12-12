class WebValidationError(ValueError):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__(str(errors))


class WebService:
    def search(self, query: dict) -> dict:
        raise NotImplementedError("web search")

    def detail(self, destination_id: str, month: int, query: dict | None = None) -> dict:
        raise NotImplementedError("web detail")
