"""Domain events and an in-memory, synchronous event bus.

See docs/adr/002-eventos-de-dominio-em-memoria.md.

The events live here, and not in the module that publishes them, so a module
can react to an event without importing the module that published it: stock
listens to OrderPlaced without depending on orders.

Delivery is synchronous: publish() calls every handler before it returns,
inside the database transaction that the publisher passes along. If a handler
raises, the error reaches the publisher and the whole transaction is undone.
"""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import Connection


@dataclass(frozen=True)
class OrderPlaced:
    """An order was saved (checkout rule C12).

    Only ids and numbers: a module that reacts needs no title or customer data.
    """

    order_id: int
    lines: tuple[tuple[int, int], ...]  # (book_id, quantity)
    total_cents: int


Handler = Callable[[object, Connection], None]

_handlers: dict[type, list[Handler]] = defaultdict(list)


def subscribe(event_type: type, handler: Handler) -> None:
    """Call ``handler(event, tx)`` for every published event of this type."""
    # Subscribing twice (for example when a module is imported again in a
    # test) must not run the handler twice.
    if handler not in _handlers[event_type]:
        _handlers[event_type].append(handler)


def unsubscribe(event_type: type, handler: Handler) -> None:
    if handler in _handlers[event_type]:
        _handlers[event_type].remove(handler)


def publish(event: object, tx: Connection) -> None:
    """Deliver the event to every handler, now, inside the transaction ``tx``."""
    for handler in _handlers[type(event)]:
        handler(event, tx)
