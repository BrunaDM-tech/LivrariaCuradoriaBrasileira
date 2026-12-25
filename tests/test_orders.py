import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import engine
from main import app
from modules.orders import api as orders

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def sample_order(admin_client):
    book_a = admin_client.post("/books", json={"title": "Test Book A", "author": "Author A", "price": 20.0, "genre": "Romance", "stock": 10}).json()
    book_b = admin_client.post("/books", json={"title": "Test Book B", "author": "Author B", "price": 15.0, "genre": "Poetry", "stock": 10}).json()

    # Two copies of book A added one at a time, as the terminal app does
    lines = [(book_a["id"], 1), (book_a["id"], 1), (book_b["id"], 1)]
    order_id = orders.place_order("Test Customer", "customer@test.com", lines).id

    yield {"order_id": order_id, "book_a": book_a, "book_b": book_b}

    # Order matters: foreign keys block deleting a row that is still referenced
    with engine.begin() as conn:
        customer_id = conn.execute(text("SELECT cliente_id FROM pedidos WHERE id = :id"), {"id": order_id}).scalar()
        conn.execute(text("DELETE FROM itens_pedidos WHERE pedido_id = :id"), {"id": order_id})
        conn.execute(text("DELETE FROM pedidos WHERE id = :id"), {"id": order_id})
        conn.execute(text("DELETE FROM clientes WHERE id = :id"), {"id": customer_id})
        conn.execute(text("DELETE FROM livros WHERE id IN (:a, :b)"), {"a": book_a["id"], "b": book_b["id"]})


def test_get_nonexistent_order_returns_404(admin_client):
    response = admin_client.get("/orders/999999")
    assert response.status_code == 404


def test_get_order_returns_customer_books_and_total(sample_order, admin_client):
    response = admin_client.get(f"/orders/{sample_order['order_id']}")
    assert response.status_code == 200

    order = response.json()
    assert order["customer_name"] == "Test Customer"
    # The same book is one line with the quantity added up
    assert [(item["title"], item["quantity"]) for item in order["items"]] == [("Test Book A", 2), ("Test Book B", 1)]
    expected_total = 20.0 + 20.0 + 15.0
    assert order["total"] == expected_total


def test_order_keeps_the_title_of_the_day_it_was_bought(sample_order, admin_client):
    # C20: like the price (C7), the title is saved with the item
    book = sample_order["book_a"]
    fields = {"title": "Test Book A, revised edition", "author": book["author"], "price": book["price"], "genre": book["genre"]}
    assert admin_client.put(f"/books/{book['id']}", json=fields).status_code == 200

    order = admin_client.get(f"/orders/{sample_order['order_id']}").json()

    assert [item["title"] for item in order["items"]] == ["Test Book A", "Test Book B"]


def test_old_order_with_one_line_per_copy_is_shown_as_saved(sample_order, admin_client):
    # Orders saved before step 3 have one line per copy of the same book
    book_id = sample_order["book_b"]["id"]
    with engine.begin() as conn:
        customer_id = conn.execute(
            text("INSERT INTO clientes (nome, email) VALUES ('Old Customer', 'old@test.com') RETURNING id")
        ).scalar()
        order_id = conn.execute(
            text("INSERT INTO pedidos (cliente_id, data) VALUES (:c, '2026-01-01') RETURNING id"), {"c": customer_id}
        ).scalar()
        for _ in range(2):
            conn.execute(
                text("INSERT INTO itens_pedidos (pedido_id, livro_id, titulo, quantidade, preco_unitario) VALUES (:o, :b, 'Test Book B', 1, 15.00)"),
                {"o": order_id, "b": book_id},
            )
    try:
        order = admin_client.get(f"/orders/{order_id}").json()
        assert [(item["title"], item["quantity"]) for item in order["items"]] == [("Test Book B", 1), ("Test Book B", 1)]
        assert order["total"] == 30.0
    finally:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM itens_pedidos WHERE pedido_id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM pedidos WHERE id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM clientes WHERE id = :id"), {"id": customer_id})


def test_old_order_that_breaks_a_rule_is_still_shown(sample_order, admin_client):
    # Saved before the email rule was checked; reading it must not return 500
    book_id = sample_order["book_b"]["id"]
    with engine.begin() as conn:
        customer_id = conn.execute(
            text("INSERT INTO clientes (nome, email) VALUES ('Old Customer', 'sem-arroba') RETURNING id")
        ).scalar()
        order_id = conn.execute(
            text("INSERT INTO pedidos (cliente_id, data) VALUES (:c, '2026-01-01') RETURNING id"), {"c": customer_id}
        ).scalar()
        conn.execute(
            text("INSERT INTO itens_pedidos (pedido_id, livro_id, titulo, quantidade, preco_unitario) VALUES (:o, :b, 'Test Book B', 1, 15.00)"),
            {"o": order_id, "b": book_id},
        )
    try:
        response = admin_client.get(f"/orders/{order_id}")
        assert response.status_code == 200
        assert response.json()["total"] == 15.0
    finally:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM itens_pedidos WHERE pedido_id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM pedidos WHERE id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM clientes WHERE id = :id"), {"id": customer_id})


def test_create_db_fills_the_title_of_old_items(sample_order, admin_client):
    # C20: items saved before the title column have no title; create_db.py
    # fills them with the title the book has now
    book_id = sample_order["book_b"]["id"]
    with engine.begin() as conn:
        customer_id = conn.execute(
            text("INSERT INTO clientes (nome, email) VALUES ('Old Customer', 'old@test.com') RETURNING id")
        ).scalar()
        order_id = conn.execute(
            text("INSERT INTO pedidos (cliente_id, data) VALUES (:c, '2026-01-01') RETURNING id"), {"c": customer_id}
        ).scalar()
        conn.execute(
            text("INSERT INTO itens_pedidos (pedido_id, livro_id, quantidade, preco_unitario) VALUES (:o, :b, 1, 15.00)"),
            {"o": order_id, "b": book_id},
        )
    try:
        subprocess.run([sys.executable, "create_db.py"], cwd=ROOT, check=True, capture_output=True)

        order = admin_client.get(f"/orders/{order_id}").json()
        assert [item["title"] for item in order["items"]] == ["Test Book B"]
    finally:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM itens_pedidos WHERE pedido_id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM pedidos WHERE id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM clientes WHERE id = :id"), {"id": customer_id})


def test_delete_sold_book_returns_409(sample_order, admin_client):
    book_id = sample_order["book_a"]["id"]

    response = admin_client.delete(f"/books/{book_id}")
    assert response.status_code == 409

    # The book stays in the catalog
    response = client.get(f"/books/{book_id}")
    assert response.status_code == 200


def test_best_sellers_with_zero_limit_returns_422(admin_client):
    response = admin_client.get("/reports/best-sellers", params={"limit": 0})
    assert response.status_code == 422


def test_best_sellers_sums_sales_per_book(sample_order, admin_client):
    response = admin_client.get("/reports/best-sellers", params={"limit": 50})
    assert response.status_code == 200

    ranking = response.json()
    ids = [book["book_id"] for book in ranking]
    book_a = ranking[ids.index(sample_order["book_a"]["id"])]
    book_b = ranking[ids.index(sample_order["book_b"]["id"])]

    assert book_a["quantity_sold"] == 2
    assert book_a["total_sold"] == 40.0
    assert book_b["quantity_sold"] == 1
    assert book_b["total_sold"] == 15.0
    assert ids.index(book_a["book_id"]) < ids.index(book_b["book_id"])


def test_get_order_without_key_returns_401(sample_order):
    response = client.get(f"/orders/{sample_order['order_id']}")
    assert response.status_code == 401


def test_best_sellers_without_key_returns_401():
    response = client.get("/reports/best-sellers")
    assert response.status_code == 401
