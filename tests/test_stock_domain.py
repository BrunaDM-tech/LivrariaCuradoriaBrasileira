"""Stock rules and the event bus, checked without the database.

The rule codes refer to specs/estoque/estoque.md.
"""

import pytest

from modules.shared import events
from modules.stock.domain import InvalidRestock, StockItem, check_restock


def test_stock_cannot_be_negative():
    # E1
    with pytest.raises(ValueError):
        StockItem(book_id=1, quantity=-1)


def test_book_with_zero_copies_is_sold_out():
    # E7
    assert StockItem(1, 0).available is False
    assert StockItem(1, 1).available is True


def test_can_supply_up_to_the_quantity():
    item = StockItem(1, 2)
    assert item.can_supply(2)
    assert not item.can_supply(3)


@pytest.mark.parametrize("amount", [0, -5])
def test_restock_must_add_more_than_zero(amount):
    # E8
    with pytest.raises(InvalidRestock):
        check_restock(amount)


class Thing:
    pass


def test_bus_delivers_the_event_and_the_transaction_now():
    received = []

    def handler(event, tx):
        received.append((event, tx))

    events.subscribe(Thing, handler)
    try:
        event = Thing()
        events.publish(event, tx="the-transaction")
        # Synchronous: delivered before publish returns
        assert received == [(event, "the-transaction")]
    finally:
        events.unsubscribe(Thing, handler)


def test_subscribing_twice_runs_the_handler_once():
    calls = []

    def handler(event, tx):
        calls.append(event)

    events.subscribe(Thing, handler)
    events.subscribe(Thing, handler)
    try:
        events.publish(Thing(), tx=None)
        assert len(calls) == 1
    finally:
        events.unsubscribe(Thing, handler)


def test_an_error_in_a_handler_reaches_the_publisher():
    # This is how the stock undoes an order: its handler raises
    def handler(event, tx):
        raise RuntimeError("no stock")

    events.subscribe(Thing, handler)
    try:
        with pytest.raises(RuntimeError):
            events.publish(Thing(), tx=None)
    finally:
        events.unsubscribe(Thing, handler)
