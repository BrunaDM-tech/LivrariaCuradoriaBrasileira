"""Public interface of the orders module.

Other code places and reads orders only through these functions.
"""

import hashlib
import json
from collections import Counter

from modules.catalog import api as catalog
from modules.orders import repository
from modules.orders.domain import InvalidOrder, Money, NotEnoughStock, Order, OrderItem, UnknownBook
from modules.shared import events
from modules.stock import api as stock

__all__ = [
    "IdempotencyKeyReused",
    "InvalidOrder",
    "Money",
    "NotEnoughStock",
    "Order",
    "OrderItem",
    "UnknownBook",
    "book_has_sales",
    "get_order",
    "place_order",
    "place_order_once",
    "prepare_order",
    "save_order",
]


class IdempotencyKeyReused(Exception):
    """The idempotency key was already used for a different order (C16).

    Idempotency is a rule of the "place an order" command, not of the order
    itself, so this error lives here and not in domain.py: the Order
    aggregate knows nothing about keys.
    """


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


def save_order(order: Order, idempotency: tuple[str, str] | None = None) -> Order:
    """Save an order built by prepare_order and return it as saved.

    The order is saved and OrderPlaced is published in one transaction. The
    stock module reacts by taking the copies out (E5); if another order took
    the last copies in the meantime (E6), it raises, and nothing is saved.

    ``idempotency`` is (key, request hash): the key is written down in the
    same transaction, before the stock is touched.
    """
    try:
        with repository.transaction() as tx:
            order_id = repository.save(order, tx)
            if idempotency is not None:
                repository.save_request(tx, *idempotency, order_id)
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


def place_order_once(
    customer_name: str, customer_email: str, lines: list[tuple[int, int]], idempotency_key: str
) -> tuple[Order, bool]:
    """Place an order at most once per idempotency key.

    Returns (order, replayed). replayed is True when the key had already
    placed this same order: nothing new is saved and the stock does not
    change (C15). Raises IdempotencyKeyReused when the key placed a
    different order (C16). A request that fails saves nothing, not even
    the key, so it can be tried again (C18).
    """
    request_hash = _request_hash(customer_name, customer_email, lines)

    # Fast path: the key is already written down
    saved = repository.find_request(idempotency_key)
    if saved is not None:
        return _replay(saved, request_hash), True

    order = prepare_order(customer_name, customer_email, lines)
    try:
        return save_order(order, idempotency=(idempotency_key, request_hash)), False
    except repository.KeyAlreadySaved:
        # C17: a request with the same key saved first, while this one was
        # being prepared. This one was undone whole; answer with that order.
        return _replay(repository.find_request(idempotency_key), request_hash), True


def _replay(saved: repository.SavedRequest, request_hash: str) -> Order:
    if saved.request_hash != request_hash:
        raise IdempotencyKeyReused()
    return repository.find_by_id(saved.order_id)


def _request_hash(customer_name: str, customer_email: str, lines: list[tuple[int, int]]) -> str:
    """A fingerprint of what was asked for.

    Written the same way as the order is (C14: one line per book, quantities
    added up), so [(1, 1), (1, 1)] and [(1, 2)] are the same request.
    """
    quantities = Counter()
    for book_id, quantity in lines:
        quantities[book_id] += quantity
    request = {
        "name": customer_name.strip(),
        "email": customer_email.strip(),
        "lines": sorted(quantities.items()),
    }
    return hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()


def get_order(order_id: int) -> Order | None:
    return repository.find_by_id(order_id)


def book_has_sales(book_id: int) -> bool:
    """Whether the book is in at least one order."""
    return repository.book_has_sales(book_id)
