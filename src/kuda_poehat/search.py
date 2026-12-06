class SearchError(ValueError):
    pass


class Search:
    def __init__(self, catalog, destination_ids, flights):
        raise NotImplementedError("search is not implemented")

    def find(self, request):
        raise NotImplementedError("search is not implemented")
