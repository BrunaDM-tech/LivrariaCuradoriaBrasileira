"""Idempotent checkout: rules C15 to C19 of specs/pedidos/checkout.md.

The scenario behind them: the order reaches the server and is saved, but the
answer is lost on the way back, so the customer tries again.
"""

import threading
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import engine
from main import app
from modules.orders import api as orders
from modules.orders import repository

client = TestClient(app)


def body(*lines, name="Ana", email="ana@idem.test"):
    items = [{"book_id": book_id, "quantity": quantity} for book_id, quantity in lines]
    return {"customer_name": name, "customer_email": email, "items": items}


def buy(payload, key=None):
    headers = {"Idempotency-Key": key} if key is not None else {}
    return client.post("/orders", json=payload, headers=headers)


def stock_of(book_id):
    return client.get(f"/books/{book_id}").json()["stock"]


def customers_with(email):
    with engine.connect() as conn:
        return conn.execute(text("SELECT COUNT(*) FROM clientes WHERE email = :e"), {"e": email}).scalar()


def new_key():
    return str(uuid.uuid4())


def test_same_order_sent_again_returns_the_order_already_placed(make_book):
    # C15: the answer to the first request was lost; the customer tries again
    book = make_book("Dom Casmurro", stock=5)
    key, payload = new_key(), body((book["id"], 2), email="c15@idem.test")

    first = buy(payload, key)
    again = buy(payload, key)

    assert first.status_code == again.status_code == 201
    assert again.json() == first.json()  # same order number, items and total
    assert "Idempotent-Replayed" not in first.headers
    assert again.headers["Idempotent-Replayed"] == "true"
    assert stock_of(book["id"]) == 3  # taken out once, not twice
    assert customers_with("c15@idem.test") == 1


def test_same_order_written_differently_is_the_same_request(make_book):
    # C14 + C15: 1 + 1 copies of a book is the same order as 2 copies
    book = make_book("Dom Casmurro", stock=5)
    key = new_key()

    first = buy(body((book["id"], 1), (book["id"], 1)), key)
    again = buy(body((book["id"], 2)), key)

    assert again.json()["id"] == first.json()["id"]
    assert stock_of(book["id"]) == 3


def test_same_key_with_a_different_order_returns_422(make_book):
    # C16
    book = make_book("Dom Casmurro", stock=5)
    key = new_key()
    assert buy(body((book["id"], 1), email="c16@idem.test"), key).status_code == 201

    response = buy(body((book["id"], 2), email="c16@idem.test"), key)

    assert response.status_code == 422
    assert response.json()["detail"] == "Esta chave de idempotência já foi usada com outro pedido"
    assert stock_of(book["id"]) == 4  # only the first order took copies
    assert customers_with("c16@idem.test") == 1


def test_same_key_at_the_same_time_places_one_order(make_book, monkeypatch):
    # C17: both requests look the key up before either saves it, then both
    # save at the same time. The primary key lets only one through; the other
    # is undone whole and answers with the first one's order.
    book = make_book("Dom Casmurro", stock=5)
    key, email = new_key(), "c17@idem.test"
    both_looked = threading.Barrier(2, timeout=10)  # fail instead of hanging
    seen = threading.local()
    real_find = repository.find_request

    def find_after_both_looked(idempotency_key):
        if not getattr(seen, "looked", False):
            seen.looked = True
            both_looked.wait()
            return None  # neither request has saved the key yet
        return real_find(idempotency_key)

    monkeypatch.setattr(repository, "find_request", find_after_both_looked)
    results = []

    def checkout():
        try:
            order, replayed = orders.place_order_once("Ana", email, [(book["id"], 1)], key)
            results.append((order.id, replayed))
        except Exception as error:
            results.append(type(error).__name__)

    threads = [threading.Thread(target=checkout) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(results) == 2 and all(isinstance(result, tuple) for result in results), results
    (first_id, first_replayed), (second_id, second_replayed) = results
    assert first_id == second_id
    assert sorted([first_replayed, second_replayed]) == [False, True]
    assert stock_of(book["id"]) == 4  # one copy, not two
    assert customers_with(email) == 1  # the undone request left no customer


def test_failed_attempt_does_not_use_up_the_key(make_book, admin_client):
    # C18: a 409 saves nothing, not even the key; after a restock the same
    # key places the order
    book = make_book("Dom Casmurro", stock=0)
    key, payload = new_key(), body((book["id"], 1))

    assert buy(payload, key).status_code == 409
    admin_client.post(f"/stock/{book['id']}/restock", json={"quantity": 3})
    response = buy(payload, key)

    assert response.status_code == 201
    assert "Idempotent-Replayed" not in response.headers
    assert stock_of(book["id"]) == 2


def test_without_a_key_each_request_is_a_new_order(make_book):
    # C19: as before; clients that send no key are not affected
    book = make_book("Dom Casmurro", stock=5)
    payload = body((book["id"], 1))

    first, second = buy(payload), buy(payload)

    assert first.status_code == second.status_code == 201
    assert first.json()["id"] != second.json()["id"]
    assert stock_of(book["id"]) == 3


@pytest.mark.parametrize("key", ["", "x" * 256])
def test_key_must_have_1_to_255_characters(make_book, key):
    book = make_book("Dom Casmurro", stock=5)
    response = buy(body((book["id"], 1)), key)
    assert response.status_code == 422
    assert stock_of(book["id"]) == 5
