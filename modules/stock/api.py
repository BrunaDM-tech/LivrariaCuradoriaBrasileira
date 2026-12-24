"""Public interface of the stock module.

Other modules ask questions through these functions (direct calls). The
quantity goes down only here, when this module hears OrderPlaced (an event):
no other module changes the stock. See docs/adr/002-eventos-de-dominio-em-memoria.md.
"""

from sqlalchemy import Connection

from modules.shared import events
from modules.stock import repository
from modules.stock.domain import InvalidRestock, OutOfStock, StockItem, check_restock

__all__ = [
    "InvalidRestock",
    "OutOfStock",
    "StockItem",
    "get_stock",
    "has_quantity",
    "restock",
    "start_tracking",
    "stock_for",
]


def get_stock(book_id: int) -> StockItem:
    return stock_for([book_id])[book_id]


def stock_for(book_ids: list[int]) -> dict[int, StockItem]:
    """Stock of each book. A book with no record counts as 0 copies."""
    found = repository.quantities(book_ids)
    return {book_id: StockItem(book_id, found.get(book_id, 0)) for book_id in book_ids}


def has_quantity(book_id: int, quantity: int) -> bool:
    """E4: the question the checkout asks before placing an order."""
    return get_stock(book_id).can_supply(quantity)


def start_tracking(book_id: int, quantity: int = 0) -> StockItem:
    """E2: a new book starts with the quantity the admin gave, or 0."""
    item = StockItem(book_id, quantity)
    repository.insert(book_id, quantity)
    return item


def restock(book_id: int, amount: int) -> StockItem:
    """E8 and E9: add copies; a sold-out book can be bought again."""
    check_restock(amount)
    return StockItem(book_id, repository.increase(book_id, amount))


def _on_order_placed(event: events.OrderPlaced, tx: Connection) -> None:
    """E5 and E6: take the sold copies out, in the order's own transaction.

    Raising OutOfStock undoes the whole order: customer, order and items.
    """
    # Always in book id order. Each UPDATE locks the book's row until the
    # order ends; if one order locked A then B and another B then A, each
    # would wait for the other (a deadlock) and PostgreSQL would fail one.
    for book_id, quantity in sorted(event.lines):
        if not repository.decrease(tx, book_id, quantity):
            raise OutOfStock(book_id)


# The orders module asks has_quantity, so it always imports this file before
# it places an order: the listener is registered before the first OrderPlaced.
events.subscribe(events.OrderPlaced, _on_order_placed)
