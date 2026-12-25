from datetime import date
from typing import NamedTuple

from psycopg.errors import UniqueViolation
from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from database import engine
from modules.orders.domain import Money, Order, OrderItem


class KeyAlreadySaved(Exception):
    """Another request saved this idempotency key first (C17)."""


class SavedRequest(NamedTuple):
    request_hash: str
    order_id: int


def find_request(idempotency_key: str) -> SavedRequest | None:
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT request_hash, order_id FROM order_requests WHERE idempotency_key = :key"),
            {"key": idempotency_key},
        ).first()
    return SavedRequest(row.request_hash, row.order_id) if row else None


def save_request(tx: Connection, idempotency_key: str, request_hash: str, order_id: int) -> None:
    """Write the key down in the order's transaction.

    The key is the table's primary key. If another request with the same key
    is saving at the same time, PostgreSQL makes this INSERT wait for it; if
    that request commits, the INSERT fails, and the caller's whole
    transaction (customer, order, items and stock) is undone.
    """
    try:
        tx.execute(
            text(
                "INSERT INTO order_requests (idempotency_key, request_hash, order_id) "
                "VALUES (:key, :hash, :order_id)"
            ),
            {"key": idempotency_key, "hash": request_hash, "order_id": order_id},
        )
    except IntegrityError as error:
        if isinstance(error.orig, UniqueViolation):
            raise KeyAlreadySaved() from error
        raise


def transaction():
    """A transaction: committed at the end of the ``with`` block, undone if it raises."""
    return engine.begin()


def save(order: Order, tx: Connection) -> int:
    """Save the customer, the order and its items in the caller's transaction (C9, C13)."""
    customer_id = tx.execute(
        text("INSERT INTO clientes (nome, email) VALUES (:name, :email) RETURNING id"),
        {"name": order.customer_name, "email": order.customer_email},
    ).scalar()
    order_id = tx.execute(
        text("INSERT INTO pedidos (cliente_id, data) VALUES (:customer_id, :date) RETURNING id"),
        {"customer_id": customer_id, "date": date.today().isoformat()},
    ).scalar()
    _insert_items(tx, order_id, order.items)
    return order_id


def _insert_items(conn, order_id: int, items: tuple[OrderItem, ...]) -> None:
    for item in items:
        conn.execute(
            text(
                "INSERT INTO itens_pedidos (pedido_id, livro_id, titulo, quantidade, preco_unitario) "
                "VALUES (:order_id, :book_id, :title, :quantity, :price)"
            ),
            {
                "order_id": order_id,
                "book_id": item.book_id,
                "title": item.title,  # C20: the title of the day, like the price (C7)
                "quantity": item.quantity,
                "price": item.unit_price.to_decimal(),
            },
        )


def find_by_id(order_id: int) -> Order | None:
    with engine.connect() as conn:
        header = conn.execute(
            text(
                "SELECT pedidos.id, pedidos.data, clientes.nome, clientes.email "
                "FROM pedidos "
                "JOIN clientes ON clientes.id = pedidos.cliente_id "
                "WHERE pedidos.id = :order_id"
            ),
            {"order_id": order_id},
        ).first()
        if header is None:
            return None

        # C20: the title saved with the item, so this module never reads the
        # catalog's table (rule 2 of docs/arquitetura-c4.md)
        rows = conn.execute(
            text(
                "SELECT livro_id, titulo, quantidade, preco_unitario "
                "FROM itens_pedidos "
                "WHERE pedido_id = :order_id "
                "ORDER BY id"
            ),
            {"order_id": order_id},
        ).fetchall()

    # from_saved: an old row that breaks a checkout rule is shown, not rejected
    items = tuple(
        OrderItem.from_saved(
            book_id=row.livro_id,
            title=row.titulo,
            unit_price=Money.from_reais(row.preco_unitario),
            quantity=row.quantidade,
        )
        for row in rows
    )
    return Order.from_saved(
        customer_name=header.nome,
        customer_email=header.email,
        items=items,
        id=header.id,
        date=header.data,
    )


def book_has_sales(book_id: int) -> bool:
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM itens_pedidos WHERE livro_id = :book_id)"),
            {"book_id": book_id},
        ).scalar()
