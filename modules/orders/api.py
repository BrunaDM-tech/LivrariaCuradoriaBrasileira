"""Public interface of the orders module.

Other code places and reads orders only through these functions.
"""

from modules.catalog import api as catalog
from modules.orders import repository
from modules.orders.domain import InvalidOrder, Money, Order, OrderItem, UnknownBook

__all__ = [
    "InvalidOrder",
    "Money",
    "Order",
    "OrderItem",
    "UnknownBook",
    "book_has_sales",
    "get_order",
    "place_order",
]


def place_order(customer_name: str, customer_email: str, lines: list[tuple[int, int]]) -> Order:
    """Place an order for (book_id, quantity) lines and return it as saved.

    Raises UnknownBook if a book is not in the catalog and InvalidOrder if
    the order breaks a checkout rule. Nothing is saved in either case.
    """
    items = []
    for book_id, quantity in lines:
        try:
            book = catalog.get_book(book_id)
        except catalog.BookNotFound:
            raise UnknownBook(book_id)
        # C1: the price comes from the catalog, never from the client
        items.append(OrderItem(book.id, book.title, Money.from_reais(book.price), quantity))

    order = Order.new(customer_name, customer_email, items)
    order_id = repository.save(order)
    return repository.find_by_id(order_id)


def get_order(order_id: int) -> Order | None:
    return repository.find_by_id(order_id)


def book_has_sales(book_id: int) -> bool:
    """Whether the book is in at least one order."""
    return repository.book_has_sales(book_id)
