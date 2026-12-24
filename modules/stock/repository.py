from sqlalchemy import Connection, text

from database import engine


def quantities(book_ids: list[int] | None = None) -> dict[int, int]:
    """Quantity per book id; every book when ``book_ids`` is None."""
    query = "SELECT book_id, quantity FROM stock"
    params = {}
    if book_ids is not None:
        if not book_ids:
            return {}
        query += " WHERE book_id = ANY(:ids)"
        params["ids"] = list(book_ids)
    with engine.connect() as conn:
        return {row.book_id: row.quantity for row in conn.execute(text(query), params)}


def insert(book_id: int, quantity: int) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO stock (book_id, quantity) VALUES (:book_id, :quantity) ON CONFLICT (book_id) DO NOTHING"),
            {"book_id": book_id, "quantity": quantity},
        )


def increase(book_id: int, amount: int) -> int:
    """Add copies and return the new quantity. Starts the record if it is missing."""
    with engine.begin() as conn:
        return conn.execute(
            text(
                "INSERT INTO stock (book_id, quantity) VALUES (:book_id, :amount) "
                "ON CONFLICT (book_id) DO UPDATE SET quantity = stock.quantity + EXCLUDED.quantity "
                "RETURNING quantity"
            ),
            {"book_id": book_id, "amount": amount},
        ).scalar()


def decrease(tx: Connection, book_id: int, quantity: int) -> bool:
    """Take copies out, inside the caller's transaction. False if there were not enough.

    The check and the change are one statement (E6). PostgreSQL locks the row,
    so a second order for the same book waits for the first to finish, then
    checks the WHERE again against the new quantity. Checking first in Python
    and updating after would let two orders both see the last copy.
    """
    result = tx.execute(
        text(
            "UPDATE stock SET quantity = quantity - :quantity "
            "WHERE book_id = :book_id AND quantity >= :quantity"
        ),
        {"book_id": book_id, "quantity": quantity},
    )
    return result.rowcount == 1
