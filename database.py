import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv(Path(__file__).resolve().parent / ".env")

def normalize_database_url(url):
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


engine = create_engine(normalize_database_url(os.environ["DATABASE_URL"]))


def add_customer(name, email):
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "INSERT INTO clientes (nome, email) "
                "VALUES (:name, :email) "
                "RETURNING id"
            ),
            {"name": name, "email": email},
        )
        return result.scalar()


def add_order(customer_id, cart):
    with engine.begin() as conn:
        order_id = conn.execute(
            text(
                "INSERT INTO pedidos (cliente_id, data) "
                "VALUES (:customer_id, :data) "
                "RETURNING id"
            ),
            {"customer_id": customer_id, "data": date.today().isoformat()},
        ).scalar()

        for book in cart:
            conn.execute(
                text(
                    "INSERT INTO itens_pedidos "
                    "(pedido_id, livro_id, quantidade, preco_unitario) "
                    "VALUES (:order_id, :book_id, 1, :price)"
                ),
                {"order_id": order_id, "book_id": book.id, "price": book._price},
            )
        return order_id


def find_order_by_id(order_id):
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT pedidos.id, pedidos.data, clientes.nome "
                "FROM pedidos "
                "JOIN clientes ON clientes.id = pedidos.cliente_id "
                "WHERE pedidos.id = :order_id"
            ),
            {"order_id": order_id},
        )
        return result.first()


def list_order_items(order_id):
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT livros.id, livros.titulo, itens_pedidos.quantidade, "
                "itens_pedidos.preco_unitario "
                "FROM itens_pedidos "
                "JOIN livros ON livros.id = itens_pedidos.livro_id "
                "WHERE itens_pedidos.pedido_id = :order_id "
                "ORDER BY itens_pedidos.id"
            ),
            {"order_id": order_id},
        )
        return result.fetchall()


def list_best_sellers(limit):
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT livros.id, livros.titulo, livros.autor, "
                "SUM(itens_pedidos.quantidade) AS quantidade_vendida, "
                "SUM(itens_pedidos.quantidade * itens_pedidos.preco_unitario) AS total_vendido "
                "FROM itens_pedidos "
                "JOIN livros ON livros.id = itens_pedidos.livro_id "
                "GROUP BY livros.id, livros.titulo, livros.autor "
                "ORDER BY quantidade_vendida DESC, total_vendido DESC, livros.id "
                "LIMIT :limit"
            ),
            {"limit": limit},
        )
        return result.fetchall()
