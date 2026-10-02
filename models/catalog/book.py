from models.catalog.catalog_item import CatalogItem


class Book(CatalogItem):
    def __init__(self, title, price, author, genre):
        super().__init__(title, price)
        self.author = author
        self.genre = genre

    def __str__(self):
        return self._title

    def apply_discount(self):
        self._price -= self._price * 0.10