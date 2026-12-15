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


def add_book(title, author, price, genre):
    with engine.begin() as conn:
        return conn.execute(
            text(
                "INSERT INTO livros (titulo, autor, preco, genero) "
                "VALUES (:title, :author, :price, :genre) "
                "RETURNING id"
            ),
            {"title": title, "author": author, "price": price, "genre": genre},
        ).scalar()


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


def insert_book(title, author, price, genre):
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "INSERT INTO livros (titulo, autor, preco, genero) "
                "VALUES (:title, :author, :price, :genre) "
                "RETURNING *"
            ),
            {"title": title, "author": author, "price": price, "genre": genre},
        )
        return result.first()


def find_book_by_id(book_id):
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT * FROM livros WHERE id = :id"),
            {"id": book_id},
        )
        return result.first()


def update_price(book_id, new_price):
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE livros SET preco = :new_price WHERE id = :book_id"),
            {"new_price": new_price, "book_id": book_id},
        )


def list_books():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM livros ORDER BY id"))
        return result.fetchall()


def list_books_by_genre(genre):
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT * FROM livros "
                "WHERE LOWER(genero) = LOWER(:genre) ORDER BY id"
            ),
            {"genre": genre},
        )
        return result.fetchall()


def list_books_by_max_price(max_price):
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT * FROM livros WHERE preco <= :max_price ORDER BY id"),
            {"max_price": max_price},
        )
        return result.fetchall()


def list_books_by_min_price(min_price):
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT * FROM livros WHERE preco >= :min_price ORDER BY id"),
            {"min_price": min_price},
        )
        return result.fetchall()


def search_books(genre=None, min_price=None, max_price=None, title=None):
    query = "SELECT * FROM livros WHERE 1=1"
    params = {}

    if genre is not None:
        query += " AND genero ILIKE :genre"
        params["genre"] = f"%{genre}%"
    if min_price is not None:
        query += " AND preco >= :min_price"
        params["min_price"] = min_price
    if max_price is not None:
        query += " AND preco <= :max_price"
        params["max_price"] = max_price
    if title is not None:
        query += " AND titulo ILIKE :title"
        params["title"] = f"%{title}%"

    query += " ORDER BY id"

    with engine.connect() as conn:
        result = conn.execute(text(query), params)
        return result.fetchall()


def update_book(book_id, title, author, price, genre):
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE livros "
                "SET titulo = :title, autor = :author, preco = :price, genero = :genre "
                "WHERE id = :book_id"
            ),
            {
                "title": title,
                "author": author,
                "price": price,
                "genre": genre,
                "book_id": book_id,
            },
        )
    return find_book_by_id(book_id)


def book_has_sales(book_id):
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM itens_pedidos WHERE livro_id = :book_id)"),
            {"book_id": book_id},
        )
        return result.scalar()


def remove_book(book_id: int):
    with engine.begin() as conn:
        conn.execute(
            text("DELETE FROM livros WHERE id = :book_id"),
            {"book_id": book_id},
        )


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


if __name__ == "__main__":
    for book in list_books():
        print(book)