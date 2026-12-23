"""The catalog module on its own, without going through HTTP."""

import pytest

from models.bookstore import to_cart_book
from modules.catalog import api as catalog


@pytest.fixture
def book():
    created = catalog.create_book("Catalog Module Book", "Author", 31.5, "Teste Exato")
    yield created
    try:
        catalog.remove_book(created.id)
    except catalog.BookNotFound:
        pass


def test_min_price_greater_than_max_raises():
    with pytest.raises(catalog.InvalidPriceRange):
        catalog.search_books(min_price=50, max_price=10)


def test_unknown_book_raises_not_found():
    with pytest.raises(catalog.BookNotFound):
        catalog.get_book(999999)


def test_update_and_remove_unknown_book_raise_not_found():
    with pytest.raises(catalog.BookNotFound):
        catalog.update_book(999999, "Title", "Author", 10.0, "Genre")
    with pytest.raises(catalog.BookNotFound):
        catalog.remove_book(999999)


def test_create_get_update_and_remove(book):
    assert catalog.get_book(book.id) == book
    assert book.price == 31.5

    updated = catalog.update_book(book.id, "New Title", "New Author", 40.0, "Teste Exato")
    assert updated.title == "New Title"
    assert updated.price == 40.0

    catalog.remove_book(book.id)
    with pytest.raises(catalog.BookNotFound):
        catalog.get_book(book.id)


def test_genre_search_is_partial_but_genre_list_is_exact(book):
    partial = catalog.search_books(genre="teste ex")
    assert book.id in [found.id for found in partial]

    assert book.id not in [found.id for found in catalog.list_books_by_genre("teste ex")]
    assert book.id in [found.id for found in catalog.list_books_by_genre("TESTE EXATO")]


def test_terminal_cart_book_keeps_the_id(book):
    # The terminal used to drop the id of filtered books, and placing the order failed
    assert to_cart_book(book).id == book.id
