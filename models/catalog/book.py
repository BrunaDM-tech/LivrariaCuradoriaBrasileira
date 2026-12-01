from models.catalog.catalog_item import CatalogItem


class Book(CatalogItem):
    def __init__(self, title, price, author, genre):
        super().__init__(title, price)
        self.author = author
        self.genre = genre

    def __str__(self):
        return self._title

class Book(CatalogItem):
    def __init__(self, title, price, author, genre, book_id=None):
        super().__init__(title, price)
        self.author = author
        self.genre = genre
        self.id = book_id