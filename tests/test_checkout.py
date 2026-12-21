import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import engine
from main import app

client = TestClient(app)


@pytest.fixture
def books(admin_client):
    book_a = admin_client.post("/books", json={"title": "Checkout Book A", "author": "Author A", "price": 20.0, "genre": "Romance"}).json()
    book_b = admin_client.post("/books", json={"title": "Checkout Book B", "author": "Author B", "price": 15.5, "genre": "Poetry"}).json()
    created_orders = []

    yield {"book_a": book_a, "book_b": book_b, "orders": created_orders}

    # Order matters: foreign keys block deleting a row that is still referenced
    with engine.begin() as conn:
        for order_id in created_orders:
            customer_id = conn.execute(text("SELECT cliente_id FROM pedidos WHERE id = :id"), {"id": order_id}).scalar()
            conn.execute(text("DELETE FROM itens_pedidos WHERE pedido_id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM pedidos WHERE id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM clientes WHERE id = :id"), {"id": customer_id})
        conn.execute(text("DELETE FROM livros WHERE id IN (:a, :b)"), {"a": book_a["id"], "b": book_b["id"]})


def order_body(items, name="Maria", email="maria@test.com"):
    return {"customer_name": name, "customer_email": email, "items": items}


def test_create_order_saves_items_and_total(books, admin_client):
    items = [
        {"book_id": books["book_a"]["id"], "quantity": 2},
        {"book_id": books["book_b"]["id"]},
    ]
    response = client.post("/orders", json=order_body(items))
    assert response.status_code == 201

    order = response.json()
    books["orders"].append(order["id"])
    assert order["customer_name"] == "Maria"
    assert [item["title"] for item in order["items"]] == ["Checkout Book A", "Checkout Book A", "Checkout Book B"]
    assert order["total"] == 20.0 + 20.0 + 15.5

    # The order can be read back with GET /orders/{id}
    assert admin_client.get(f"/orders/{order['id']}").json() == order


def test_create_order_uses_database_price(books):
    # A price sent by the client is ignored
    items = [{"book_id": books["book_a"]["id"], "quantity": 1, "unit_price": 0.01}]
    response = client.post("/orders", json=order_body(items))
    assert response.status_code == 201

    order = response.json()
    books["orders"].append(order["id"])
    assert order["total"] == 20.0


def test_create_order_counts_in_best_sellers(books, admin_client):
    items = [{"book_id": books["book_b"]["id"], "quantity": 3}]
    order = client.post("/orders", json=order_body(items)).json()
    books["orders"].append(order["id"])

    ranking = admin_client.get("/reports/best-sellers", params={"limit": 50}).json()
    book_b = next(book for book in ranking if book["book_id"] == books["book_b"]["id"])
    assert book_b["quantity_sold"] == 3


def test_create_order_with_unknown_book_returns_404(books):
    items = [{"book_id": 999999, "quantity": 1}]
    response = client.post("/orders", json=order_body(items))
    assert response.status_code == 404


def test_create_order_with_empty_cart_returns_422():
    response = client.post("/orders", json=order_body([]))
    assert response.status_code == 422


def test_create_order_with_zero_quantity_returns_422(books):
    items = [{"book_id": books["book_a"]["id"], "quantity": 0}]
    response = client.post("/orders", json=order_body(items))
    assert response.status_code == 422


@pytest.mark.parametrize("email", ["", "maria.test.com"])
def test_create_order_with_invalid_email_returns_422(books, email):
    items = [{"book_id": books["book_a"]["id"]}]
    response = client.post("/orders", json=order_body(items, email=email))
    assert response.status_code == 422


def test_create_order_with_blank_name_returns_422(books):
    items = [{"book_id": books["book_a"]["id"]}]
    response = client.post("/orders", json=order_body(items, name="   "))
    assert response.status_code == 422
