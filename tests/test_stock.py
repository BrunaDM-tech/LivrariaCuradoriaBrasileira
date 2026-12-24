"""Stock scenarios from specs/estoque/estoque.md, plus C11 and C12 of the checkout.

Each test names the rule it checks. They run against the test database.
"""

import subprocess
import sys
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import engine
from main import app
from modules.orders import api as orders
from modules.shared import events

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def make_book(admin_client):
    """Create books with a given stock; remove them and their orders afterwards."""
    created = []

    def make(title, stock=None):
        body = {"title": title, "author": "Author", "price": 30.0, "genre": "Romance"}
        if stock is not None:
            body["stock"] = stock
        book = admin_client.post("/books", json=body).json()
        created.append(book["id"])
        return book

    yield make

    with engine.begin() as conn:
        order_ids = [
            row[0]
            for row in conn.execute(
                text("SELECT DISTINCT pedido_id FROM itens_pedidos WHERE livro_id = ANY(:ids)"), {"ids": created}
            )
        ]
        customer_ids = [
            row[0]
            for row in conn.execute(text("SELECT cliente_id FROM pedidos WHERE id = ANY(:ids)"), {"ids": order_ids})
        ]
        conn.execute(text("DELETE FROM itens_pedidos WHERE pedido_id = ANY(:ids)"), {"ids": order_ids})
        conn.execute(text("DELETE FROM pedidos WHERE id = ANY(:ids)"), {"ids": order_ids})
        conn.execute(text("DELETE FROM clientes WHERE id = ANY(:ids)"), {"ids": customer_ids})
        # ON DELETE CASCADE removes the stock rows too
        conn.execute(text("DELETE FROM livros WHERE id = ANY(:ids)"), {"ids": created})


def buy(*lines, email="ana@stock.test"):
    items = [{"book_id": book_id, "quantity": quantity} for book_id, quantity in lines]
    return client.post("/orders", json={"customer_name": "Ana", "customer_email": email, "items": items})


def stock_of(book_id):
    return client.get(f"/books/{book_id}").json()["stock"]


def customers_with(email):
    with engine.connect() as conn:
        return conn.execute(text("SELECT COUNT(*) FROM clientes WHERE email = :e"), {"e": email}).scalar()


# --- E2: a new book's starting stock -------------------------------------

def test_new_book_starts_with_the_stock_given(make_book):
    # E2
    book = make_book("Dom Casmurro", stock=7)
    assert (book["stock"], book["available"]) == (7, True)


def test_new_book_without_stock_starts_sold_out(make_book):
    # E2: 0 when the admin does not say
    book = make_book("Dom Casmurro")
    assert (book["stock"], book["available"]) == (0, False)


# --- E4 and C11: the checkout asks the stock first -----------------------

def test_order_within_stock_lowers_the_stock(make_book):
    # E4: Dom Casmurro with 5, buy 2 -> order created, 3 left (E5)
    book = make_book("Dom Casmurro", stock=5)
    response = buy((book["id"], 2))
    assert response.status_code == 201
    assert stock_of(book["id"]) == 3


def test_order_beyond_stock_returns_409(make_book):
    # E4 and C11: Dom Casmurro with 1, try to buy 2
    book = make_book("Dom Casmurro", stock=1)
    email = "c11@stock.test"
    response = buy((book["id"], 2), email=email)

    assert response.status_code == 409
    assert response.json()["detail"] == "Estoque insuficiente para Dom Casmurro"
    assert customers_with(email) == 0  # no order, no customer
    assert stock_of(book["id"]) == 1


def test_one_sold_out_item_rejects_the_whole_order(make_book):
    # E4: Dom Casmurro with 5 and O Quinze with 0, buy 1 of each
    dom = make_book("Dom Casmurro", stock=5)
    quinze = make_book("O Quinze", stock=0)
    email = "whole-order@stock.test"
    response = buy((dom["id"], 1), (quinze["id"], 1), email=email)

    assert response.status_code == 409
    assert response.json()["detail"] == "Estoque insuficiente para O Quinze"
    assert customers_with(email) == 0
    assert stock_of(dom["id"]) == 5


def test_same_book_sent_twice_is_checked_with_its_total(make_book):
    # C14 + E4: 1 + 2 of a book with 2 copies is 3 copies, so it is refused
    book = make_book("Dom Casmurro", stock=2)
    response = buy((book["id"], 1), (book["id"], 2))
    assert response.status_code == 409
    assert stock_of(book["id"]) == 2


# --- E6: the last copy ---------------------------------------------------

def test_last_copy_goes_to_one_order_only(make_book):
    # E6, step by step: both customers pass the check (both see 1 copy),
    # and only then both save. Without "AND quantity >= :quantity" in the
    # UPDATE, the second order would be saved and the stock would end at -1.
    book = make_book("Olhos d'Água", stock=1)
    first = orders.prepare_order("Ana", "ana@e6.test", [(book["id"], 1)])
    second = orders.prepare_order("Bia", "bia@e6.test", [(book["id"], 1)])

    orders.save_order(first)
    with pytest.raises(orders.NotEnoughStock) as error:
        orders.save_order(second)

    assert str(error.value) == "Estoque insuficiente para Olhos d'Água"
    assert stock_of(book["id"]) == 0
    # The failed order was undone whole: not even the customer is left (C13)
    assert customers_with("bia@e6.test") == 0


def test_two_customers_at_the_same_time_for_the_last_copy(make_book):
    # E6, with two real threads and two database connections at once. Both
    # pass the check first, then both save together, so the race is decided
    # by the UPDATE in the database and not by the check.
    book = make_book("Olhos d'Água", stock=1)
    both_checked = threading.Barrier(2)
    results = []

    def checkout(email):
        order = orders.prepare_order("Cliente", email, [(book["id"], 1)])
        both_checked.wait()
        try:
            orders.save_order(order)
            results.append("201")
        except orders.NotEnoughStock:
            results.append("409")
        except Exception as error:
            results.append(type(error).__name__)

    threads = [threading.Thread(target=checkout, args=(f"thread{i}@e6.test",)) for i in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == ["201", "409"]
    assert stock_of(book["id"]) == 0  # never -1


def test_orders_with_the_same_books_in_opposite_order_do_not_deadlock(make_book):
    # Ana buys A then B, Bia buys B then A, at the same time. Without taking
    # the stock out in a fixed order, each could lock one row and wait for
    # the other, and PostgreSQL would cancel one with a deadlock error.
    book_a = make_book("Livro A", stock=50)
    book_b = make_book("Livro B", stock=50)
    rounds = 10
    both_checked = threading.Barrier(2)
    errors = []

    def checkout(email, lines):
        for _ in range(rounds):
            order = orders.prepare_order("Cliente", email, lines)
            both_checked.wait()
            try:
                orders.save_order(order)
            except Exception as error:
                errors.append(type(error).__name__)

    threads = [
        threading.Thread(target=checkout, args=("ana@lock.test", [(book_a["id"], 1), (book_b["id"], 1)])),
        threading.Thread(target=checkout, args=("bia@lock.test", [(book_b["id"], 1), (book_a["id"], 1)])),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert stock_of(book_a["id"]) == stock_of(book_b["id"]) == 50 - 2 * rounds


# --- E7, E8, E9, E10 ------------------------------------------------------

def test_book_sells_out(make_book):
    # E7: Dom Casmurro with 2, buy 2 -> 0 and sold out
    book = make_book("Dom Casmurro", stock=2)
    assert buy((book["id"], 2)).status_code == 201

    shown = client.get(f"/books/{book['id']}").json()
    assert (shown["stock"], shown["available"]) == (0, False)
    assert buy((book["id"], 1)).status_code == 409


def test_admin_restocks(make_book, admin_client):
    # E8: 3 + 10 = 13
    book = make_book("Dom Casmurro", stock=3)
    response = admin_client.post(f"/stock/{book['id']}/restock", json={"quantity": 10})
    assert response.status_code == 200
    assert response.json() == {"book_id": book["id"], "quantity": 13, "available": True}
    assert stock_of(book["id"]) == 13


@pytest.mark.parametrize("quantity", [0, -3])
def test_invalid_restock_returns_422(make_book, admin_client, quantity):
    # E8: 0 or negative
    book = make_book("Dom Casmurro", stock=3)
    response = admin_client.post(f"/stock/{book['id']}/restock", json={"quantity": quantity})
    assert response.status_code == 422
    assert stock_of(book["id"]) == 3


def test_restock_without_admin_key_returns_401(make_book):
    # E8
    book = make_book("Dom Casmurro", stock=3)
    response = client.post(f"/stock/{book['id']}/restock", json={"quantity": 10})
    assert response.status_code == 401
    assert stock_of(book["id"]) == 3


def test_restock_of_unknown_book_returns_404(admin_client):
    response = admin_client.post("/stock/999999/restock", json={"quantity": 1})
    assert response.status_code == 404


def test_sold_out_book_can_be_bought_after_restock(make_book, admin_client):
    # E9
    book = make_book("Dom Casmurro", stock=0)
    assert buy((book["id"], 1)).status_code == 409

    admin_client.post(f"/stock/{book['id']}/restock", json={"quantity": 5})
    assert client.get(f"/books/{book['id']}").json()["available"] is True
    assert buy((book["id"], 1)).status_code == 201


def test_catalog_shows_copies_left(make_book):
    # E10: the public catalog tells the stock of each book
    book = make_book("Dom Casmurro", stock=3)
    listed = next(item for item in client.get("/books").json() if item["id"] == book["id"])
    assert (listed["stock"], listed["available"]) == (3, True)


# --- C12: the order publishes OrderPlaced ---------------------------------

def test_placed_order_publishes_order_placed(make_book):
    # C12: with the order number, the books, the quantities and the total
    book = make_book("Dom Casmurro", stock=5)
    received = []

    def spy(event, tx):
        received.append(event)

    events.subscribe(events.OrderPlaced, spy)
    try:
        order = buy((book["id"], 2)).json()
    finally:
        events.unsubscribe(events.OrderPlaced, spy)

    assert received == [events.OrderPlaced(order_id=order["id"], lines=((book["id"], 2),), total_cents=6000)]


def test_refused_order_publishes_nothing(make_book):
    book = make_book("Dom Casmurro", stock=0)
    received = []

    def spy(event, tx):
        received.append(event)

    events.subscribe(events.OrderPlaced, spy)
    try:
        assert buy((book["id"], 1)).status_code == 409
    finally:
        events.unsubscribe(events.OrderPlaced, spy)
    assert received == []


# --- Removing a book and the migration ------------------------------------

def test_removing_an_unsold_book_removes_its_stock(make_book, admin_client):
    # ON DELETE CASCADE: the stock row goes with the book
    book = make_book("Dom Casmurro", stock=4)
    assert admin_client.delete(f"/books/{book['id']}").status_code == 204
    with engine.connect() as conn:
        left = conn.execute(text("SELECT COUNT(*) FROM stock WHERE book_id = :id"), {"id": book["id"]}).scalar()
    assert left == 0


def test_running_create_db_again_keeps_every_quantity(make_book):
    # E3: the 10 starting copies are given only once, when the table is created
    book = make_book("Dom Casmurro", stock=4)
    subprocess.run([sys.executable, "create_db.py"], cwd=ROOT, check=True, capture_output=True)
    assert stock_of(book["id"]) == 4
