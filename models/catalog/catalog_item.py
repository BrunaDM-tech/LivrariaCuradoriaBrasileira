from abc import ABC, abstractmethod


class CatalogItem(ABC):
    def __init__(self, title, price):
        self._title = title
        self._price = price

    @abstractmethod
    def apply_discount(self):
        pass