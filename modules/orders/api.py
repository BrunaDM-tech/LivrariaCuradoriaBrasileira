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
    "prepare_order",
    "save_order",
]


def prepare_order(customer_name: str, customer_email: str, lines: list[tuple[int, int]]) -> Order:
    """Build an order for (book_id, quantity) lines with today's prices, without saving it.

    Lets a caller show the real total before the payment. Raises UnknownBook
    if a book is not in the catalog and InvalidOrder if the order breaks a
    checkout rule.
    """
    items = []
    for book_id, quantity in lines:
        try:
            book = catalog.get_book(book_id)
        except catalog.BookNotFound:
            raise UnknownBook(book_id)
        # C1: the price comes from the catalog, never from the client
        items.append(OrderItem(book.id, book.title, Money.from_reais(book.price), quantity))
    return Order.new(customer_name, customer_email, items)


def save_order(order: Order) -> Order:
    """Save an order built by prepare_order and return it as saved."""
    order_id = repository.save(order)
    return repository.find_by_id(order_id)


def place_order(customer_name: str, customer_email: str, lines: list[tuple[int, int]]) -> Order:
    """Build and save an order in one step. Nothing is saved if it raises."""
    return save_order(prepare_order(customer_name, customer_email, lines))


def get_order(order_id: int) -> Order | None:
    return repository.find_by_id(order_id)


def book_has_sales(book_id: int) -> bool:
    """Whether the book is in at least one order."""
    return repository.book_has_sales(book_id)
