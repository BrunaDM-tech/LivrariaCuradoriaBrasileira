from dataclasses import dataclass


@dataclass(frozen=True)
class Book:
    """A book as the catalog sees it: what the store shows and sells today."""

    id: int
    title: str
    author: str
    price: float
    genre: str


class BookNotFound(Exception):
    """No book with the given id."""


class InvalidPriceRange(Exception):
    """The minimum price is greater than the maximum price."""
