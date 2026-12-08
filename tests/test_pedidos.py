import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import add_customer, add_order, engine
from main import app
from models.catalog.book import Book

client = TestClient(app)


@pytest.fixture
def pedido_de_teste():
    livro_a = client.post("/books", json={"title": "Livro A Teste", "author": "Autora A", "price": 20.0, "genre": "Romance"}).json()
    livro_b = client.post("/books", json={"title": "Livro B Teste", "author": "Autora B", "price": 15.0, "genre": "Poesia"}).json()

    cliente_id = add_customer("Cliente Teste", "cliente@teste.com")
    carrinho = [
        Book(livro_a["title"], livro_a["price"], livro_a["author"], livro_a["genre"], livro_a["id"]),
        Book(livro_a["title"], livro_a["price"], livro_a["author"], livro_a["genre"], livro_a["id"]),
        Book(livro_b["title"], livro_b["price"], livro_b["author"], livro_b["genre"], livro_b["id"]),
    ]
    pedido_id = add_order(cliente_id, carrinho)

    yield {"pedido_id": pedido_id, "livro_a": livro_a, "livro_b": livro_b}

    # A ordem importa: as chaves estrangeiras impedem apagar algo que ainda é referenciado
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM itens_pedidos WHERE pedido_id = :id"), {"id": pedido_id})
        conn.execute(text("DELETE FROM pedidos WHERE id = :id"), {"id": pedido_id})
        conn.execute(text("DELETE FROM clientes WHERE id = :id"), {"id": cliente_id})
        conn.execute(text("DELETE FROM livros WHERE id IN (:a, :b)"), {"a": livro_a["id"], "b": livro_b["id"]})


def test_buscar_pedido_que_nao_existe_da_404():
    response = client.get("/orders/999999")
    assert response.status_code == 404


def test_buscar_pedido_traz_cliente_livros_e_total(pedido_de_teste):
    response = client.get(f"/orders/{pedido_de_teste['pedido_id']}")
    assert response.status_code == 200

    pedido = response.json()
    assert pedido["customer_name"] == "Cliente Teste"
    assert [item["title"] for item in pedido["items"]] == ["Livro A Teste", "Livro A Teste", "Livro B Teste"]
    total_esperado = 20.0 + 20.0 + 15.0
    assert pedido["total"] == total_esperado


def test_apagar_livro_ja_vendido_da_409(pedido_de_teste):
    livro_id = pedido_de_teste["livro_a"]["id"]

    response = client.delete(f"/books/{livro_id}")
    assert response.status_code == 409

    # O livro continua no catálogo
    response = client.get(f"/books/{livro_id}")
    assert response.status_code == 200


def test_mais_vendidos_com_limite_zero_da_422():
    response = client.get("/reports/best-sellers", params={"limit": 0})
    assert response.status_code == 422


def test_mais_vendidos_soma_as_vendas_de_cada_livro(pedido_de_teste):
    response = client.get("/reports/best-sellers", params={"limit": 50})
    assert response.status_code == 200

    ranking = response.json()
    ids = [livro["book_id"] for livro in ranking]
    livro_a = ranking[ids.index(pedido_de_teste["livro_a"]["id"])]
    livro_b = ranking[ids.index(pedido_de_teste["livro_b"]["id"])]

    assert livro_a["quantity_sold"] == 2
    assert livro_a["total_sold"] == 40.0
    assert livro_b["quantity_sold"] == 1
    assert livro_b["total_sold"] == 15.0
    assert ids.index(livro_a["book_id"]) < ids.index(livro_b["book_id"])
