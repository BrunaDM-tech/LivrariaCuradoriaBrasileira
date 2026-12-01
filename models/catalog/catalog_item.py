from abc import ABC


class CatalogItem(ABC):
    def __init__(self, title, price):
        self._title = title
        self._price = price

   