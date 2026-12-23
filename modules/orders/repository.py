from sqlalchemy import text

from database import engine


def book_has_sales(book_id: int) -> bool:
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM itens_pedidos WHERE livro_id = :book_id)"),
            {"book_id": book_id},
        ).scalar()
