"""Public interface of the catalog. Other modules and the routes use only this file."""

from modules.catalog import repository
from modules.catalog.domain import Book, BookNotFound, InvalidPriceRange

__all__ = [
    "Book",
    "BookNotFound",
    "InvalidPriceRange",
    "create_book",
    "get_book",
    "list_books_by_genre",
    "remove_book",
    "search_books",
    "update_book",
]


def search_books(genre=None, title=None, min_price=None, max_price=None) -> list[Book]:
    """Books matching every filter given. Genre and title match partially, ignoring case."""
    if min_price is not None and max_price is not None and min_price > max_price:
        raise InvalidPriceRange()
    return repository.search(genre=genre, title=title, min_price=min_price, max_price=max_price)


def list_books_by_genre(genre: str) -> list[Book]:
    """Books whose genre is exactly ``genre``, ignoring case (used by the terminal app)."""
    return repository.find_by_exact_genre(genre)


def get_book(book_id: int) -> Book:
    book = repository.find_by_id(book_id)
    if book is None:
        raise BookNotFound(book_id)
    return book


def create_book(title: str, author: str, price: float, genre: str) -> Book:
    return repository.insert(title, author, price, genre)


def update_book(book_id: int, title: str, author: str, price: float, genre: str) -> Book:
    get_book(book_id)
    return repository.update(book_id, title, author, price, genre)


def remove_book(book_id: int) -> None:
    get_book(book_id)
    repository.delete(book_id)
