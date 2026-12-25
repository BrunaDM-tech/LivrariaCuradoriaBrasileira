import os

import pytest
from fastapi.testclient import TestClient

TEST_ADMIN_KEY = "test-admin-key"

os.environ["ADMIN_API_KEY"] = TEST_ADMIN_KEY

from main import app  # noqa: E402


@pytest.fixture
def admin_client():
    return TestClient(app, headers={"X-API-Key": TEST_ADMIN_KEY})


@pytest.fixture
def make_book(admin_client):
    """Create books with a given stock; remove them and their orders afterwards."""
    from sqlalchemy import text

    from database import engine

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
        # ON DELETE CASCADE removes the order_requests rows of these orders
        conn.execute(text("DELETE FROM pedidos WHERE id = ANY(:ids)"), {"ids": order_ids})
        conn.execute(text("DELETE FROM clientes WHERE id = ANY(:ids)"), {"ids": customer_ids})
        # ON DELETE CASCADE removes the stock rows too
        conn.execute(text("DELETE FROM livros WHERE id = ANY(:ids)"), {"ids": created})
