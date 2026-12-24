"""Public interface of the orders module.

Other code places and reads orders only through these functions.
"""

from modules.catalog import api as catalog
from modules.orders import repository
from modules.orders.domain import InvalidOrder, Money, NotEnoughStock, Order, OrderItem, UnknownBook
from modules.shared import events
from modules.stock import api as stock

__all__ = [
    "InvalidOrder",
    "Money",
    "NotEnoughStock",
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
    if a book is not in the catalog, InvalidOrder if the order breaks a
    checkout rule and NotEnoughStock if a book does not have enough copies.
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

    # C11, E4: ask the stock first (a direct call: the answer is needed now).
    # Asked after Order.new, so a book sent twice is checked with its total.
    for item in order.items:
        if not stock.has_quantity(item.book_id, item.quantity):
            raise NotEnoughStock(item.book_id, item.title)
    return order


def save_order(order: Order) -> Order:
    """Save an order built by prepare_order and return it as saved.

    The order is saved and OrderPlaced is published in one transaction. The
    stock module reacts by taking the copies out (E5); if another order took
    the last copies in the meantime (E6), it raises, and nothing is saved.
    """
    try:
        with repository.transaction() as tx:
            order_id = repository.save(order, tx)
            # C12: tell the other modules, without knowing who listens
            events.publish(
                events.OrderPlaced(
                    order_id=order_id,
                    lines=tuple((item.book_id, item.quantity) for item in order.items),
                    total_cents=order.total.cents,
                ),
                tx,
            )
    except stock.OutOfStock as error:
        title = next(item.title for item in order.items if item.book_id == error.book_id)
        raise NotEnoughStock(error.book_id, title)
    return repository.find_by_id(order_id)


def place_order(customer_name: str, customer_email: str, lines: list[tuple[int, int]]) -> Order:
    """Build and save an order in one step. Nothing is saved if it raises."""
    return save_order(prepare_order(customer_name, customer_email, lines))


def get_order(order_id: int) -> Order | None:
    return repository.find_by_id(order_id)


def book_has_sales(book_id: int) -> bool:
    """Whether the book is in at least one order."""
    return repository.book_has_sales(book_id)
