import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import add_customer, add_order, engine
from main import app
from models.catalog.book import Book

client = TestClient(app)


@pytest.fixture
def sample_order(admin_client):
    book_a = admin_client.post("/books", json={"title": "Test Book A", "author": "Author A", "price": 20.0, "genre": "Romance"}).json()
    book_b = admin_client.post("/books", json={"title": "Test Book B", "author": "Author B", "price": 15.0, "genre": "Poetry"}).json()

    customer_id = add_customer("Test Customer", "customer@test.com")
    cart = [
        Book(book_a["title"], book_a["price"], book_a["author"], book_a["genre"], book_a["id"]),
        Book(book_a["title"], book_a["price"], book_a["author"], book_a["genre"], book_a["id"]),
        Book(book_b["title"], book_b["price"], book_b["author"], book_b["genre"], book_b["id"]),
    ]
    order_id = add_order(customer_id, cart)

    yield {"order_id": order_id, "book_a": book_a, "book_b": book_b}

    # Order matters: foreign keys block deleting a row that is still referenced
    with engine.begin() as conn:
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
    assert [item["title"] for item in order["items"]] == ["Test Book A", "Test Book A", "Test Book B"]
    expected_total = 20.0 + 20.0 + 15.0
    assert order["total"] == expected_total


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
