from sqlalchemy import text

from database import engine
from modules.catalog.domain import Book


def _to_book(row) -> Book:
    return Book(
        id=row.id,
        title=row.titulo,
        author=row.autor,
        price=float(row.preco),
        genre=row.genero,
    )


def find_by_id(book_id: int) -> Book | None:
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM livros WHERE id = :id"),
            {"id": book_id},
        ).first()
    return _to_book(row) if row else None


def search(genre=None, title=None, min_price=None, max_price=None) -> list[Book]:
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
        rows = conn.execute(text(query), params).fetchall()
    return [_to_book(row) for row in rows]


def find_by_exact_genre(genre: str) -> list[Book]:
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM livros WHERE LOWER(genero) = LOWER(:genre) ORDER BY id"),
            {"genre": genre},
        ).fetchall()
    return [_to_book(row) for row in rows]


def insert(title: str, author: str, price: float, genre: str) -> Book:
    with engine.begin() as conn:
        row = conn.execute(
            text(
                "INSERT INTO livros (titulo, autor, preco, genero) "
                "VALUES (:title, :author, :price, :genre) "
                "RETURNING *"
            ),
            {"title": title, "author": author, "price": price, "genre": genre},
        ).first()
    return _to_book(row)


def update(book_id: int, title: str, author: str, price: float, genre: str) -> Book:
    with engine.begin() as conn:
        row = conn.execute(
            text(
                "UPDATE livros "
                "SET titulo = :title, autor = :author, preco = :price, genero = :genre "
                "WHERE id = :book_id "
                "RETURNING *"
            ),
            {"title": title, "author": author, "price": price, "genre": genre, "book_id": book_id},
        ).first()
    return _to_book(row)


def delete(book_id: int) -> None:
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM livros WHERE id = :book_id"), {"book_id": book_id})
