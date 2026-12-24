"""Stock and its rules, with no database or web code.

For this module a book is only an id and a quantity: title, author and price
belong to the catalog. The rule codes (E1, E7, ...) refer to
specs/estoque/estoque.md.
"""

from dataclasses import dataclass


class OutOfStock(Exception):
    """There are not enough copies of a book to sell (E4, E6)."""

    def __init__(self, book_id: int):
        super().__init__(f"Not enough stock for book {book_id}")
        self.book_id = book_id


class InvalidRestock(Exception):
    """A restock must add more than zero copies (E8)."""


@dataclass(frozen=True)
class StockItem:
    """How many copies of a book the store has."""

    book_id: int
    quantity: int

    def __post_init__(self):
        if self.quantity < 0:
            raise ValueError("Stock cannot be negative")  # E1

    @property
    def available(self) -> bool:
        # E7: a book with 0 copies is sold out and cannot be bought
        return self.quantity > 0

    def can_supply(self, quantity: int) -> bool:
        return self.quantity >= quantity


def check_restock(amount: int) -> None:
    """E8: a restock adds more than zero copies."""
    if amount <= 0:
        raise InvalidRestock("A reposição precisa ser maior que 0")
