"""Checkout in the terminal app: the order is checked BEFORE the payment.

The catalog, the database and the payment screen are replaced by fakes.
"""

import pytest

import app as terminal
from models.catalog.book import Book
from modules.orders.domain import Money, Order, OrderItem, UnknownBook


@pytest.fixture
def fakes(monkeypatch):
    calls = {"paid": [], "saved": []}
    catalog_prices = {1: "20.00", 2: "15.00"}

    def fake_prepare(name, email, lines):
        items = []
        for book_id, quantity in lines:
            if book_id not in catalog_prices:
                raise UnknownBook(book_id)
            items.append(OrderItem(book_id, f"Book {book_id}", Money.from_reais(catalog_prices[book_id]), quantity))
        return Order.new(name, email, items)

    monkeypatch.setattr(terminal.orders, "prepare_order", fake_prepare)
    monkeypatch.setattr(terminal.orders, "save_order", lambda order: calls["saved"].append(order))
    monkeypatch.setattr(terminal, "payment", lambda total: calls["paid"].append(total))
    calls["catalog_prices"] = catalog_prices
    return calls


def cart_book(book_id, price):
    return Book(f"Book {book_id}", price, "Author", "Romance", book_id)


def test_customer_pays_what_is_saved(fakes):
    cart = [cart_book(1, 20.0), cart_book(2, 15.0)]
    terminal.checkout(cart, "Ana", "ana@test.com")

    assert fakes["paid"] == [35.0]
    assert fakes["saved"][0].total == Money(3500)
    assert cart == []


def test_price_change_is_shown_and_the_new_price_is_paid(fakes, monkeypatch):
    fakes["catalog_prices"][1] = "40.00"
    monkeypatch.setattr("builtins.input", lambda prompt="": "sim")
    cart = [cart_book(1, 20.0)]

    terminal.checkout(cart, "Ana", "ana@test.com")

    # Before the fix the customer paid 20.00 and the order was saved with 40.00
    assert fakes["paid"] == [40.0]
    assert fakes["saved"][0].total == Money(4000)


def test_customer_can_refuse_the_new_price(fakes, monkeypatch):
    fakes["catalog_prices"][1] = "40.00"
    monkeypatch.setattr("builtins.input", lambda prompt="": "não")
    cart = [cart_book(1, 20.0)]

    terminal.checkout(cart, "Ana", "ana@test.com")

    assert fakes["paid"] == []
    assert fakes["saved"] == []
    assert len(cart) == 1


def test_book_removed_from_catalog_is_not_charged(fakes):
    del fakes["catalog_prices"][2]
    cart = [cart_book(1, 20.0), cart_book(2, 15.0)]

    terminal.checkout(cart, "Ana", "ana@test.com")

    # Before the fix the payment ran first and no order was saved
    assert fakes["paid"] == []
    assert fakes["saved"] == []
    assert [book.id for book in cart] == [1]
