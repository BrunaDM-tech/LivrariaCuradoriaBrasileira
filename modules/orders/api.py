"""Public interface of the orders module.

For now it only answers whether a book was ever sold. Orders, customers and
items move here in step 3 of the restructuring plan (see docs/README.md).
"""

from modules.orders import repository

__all__ = ["book_has_sales"]


def book_has_sales(book_id: int) -> bool:
    """Whether the book is in at least one order."""
    return repository.book_has_sales(book_id)
