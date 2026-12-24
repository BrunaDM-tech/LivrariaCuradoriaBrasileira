"""Rules of the order aggregate, checked without the database or the API.

The rule codes refer to specs/pedidos/checkout.md.
"""

import pytest

from modules.orders.domain import InvalidOrder, Money, Order, OrderItem


def item(book_id=1, title="Dom Casmurro", price="34.90", quantity=1):
    return OrderItem(book_id, title, Money.from_reais(price), quantity)


def test_money_adds_cents_exactly():
    # With float, 0.1 + 0.2 is 0.30000000000000004
    assert Money.from_reais(0.1) + Money.from_reais(0.2) == Money.from_reais(0.3)
    assert (Money.from_reais(0.1) + Money.from_reais(0.2)).to_reais() == 0.3


def test_money_reads_float_prices_without_losing_a_cent():
    assert Money.from_reais(34.9).cents == 3490
    assert Money.from_reais(19.99).cents == 1999


def test_money_cannot_be_negative():
    with pytest.raises(ValueError):
        Money(-1)


def test_total_is_price_times_quantity():
    # C8: 2 x 34.90 + 1 x 29.90 = 99.70, exactly
    order = Order.new("Ana", "ana@test.com", [
        item(1, "Dom Casmurro", "34.90", 2),
        item(2, "A Hora da Estrela", "29.90", 1),
    ])
    assert order.total == Money(9970)


def test_same_book_becomes_one_line():
    # C14
    order = Order.new("Ana", "ana@test.com", [item(quantity=1), item(quantity=2)])
    assert [(line.book_id, line.quantity) for line in order.items] == [(1, 3)]


def test_order_needs_at_least_one_item():
    # C2
    with pytest.raises(InvalidOrder):
        Order.new("Ana", "ana@test.com", [])


def test_quantity_must_be_at_least_one():
    # C3
    with pytest.raises(InvalidOrder):
        item(quantity=0)


@pytest.mark.parametrize("name", ["", "   "])
def test_name_cannot_be_blank(name):
    # C5
    with pytest.raises(InvalidOrder):
        Order.new(name, "ana@test.com", [item()])


def test_email_needs_an_at():
    # C6
    with pytest.raises(InvalidOrder):
        Order.new("Ana", "ana.test.com", [item()])


def test_saved_order_is_read_back_without_checking_the_rules_again():
    # An old row that breaks a rule must still be readable, not raise
    old_item = OrderItem.from_saved(1, "Dom Casmurro", Money.from_reais("34.90"), 0)
    order = Order.from_saved(" ", "sem-arroba", (), id=7, date="2020-01-01")
    assert old_item.quantity == 0
    assert (order.id, order.items, order.total) == (7, (), Money(0))
