from sqlalchemy import text

from database import engine

with engine.begin() as conn:

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS livros (
            id SERIAL PRIMARY KEY,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL,
            preco NUMERIC(10, 2) NOT NULL,
            genero TEXT NOT NULL
        )
    """))

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS clientes (
            id SERIAL PRIMARY KEY,
            nome TEXT NOT NULL,
            email TEXT NOT NULL
        )
    """))

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id SERIAL PRIMARY KEY,
            cliente_id INTEGER NOT NULL,
            data TEXT NOT NULL,
            FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        )
    """))

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS itens_pedidos (
            id SERIAL PRIMARY KEY,
            pedido_id INTEGER NOT NULL,
            livro_id INTEGER NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario NUMERIC(10, 2) NOT NULL,
            FOREIGN KEY (pedido_id) REFERENCES pedidos(id),
            FOREIGN KEY (livro_id) REFERENCES livros(id)
        )
    """))

    # The title of the day it was bought (checkout rule C20), so reading an
    # order does not need the catalog's table. Left nullable on purpose: this
    # runs before the merge, while the old code still saves items without a
    # title (expand and contract). The UPDATE fills old items with the title
    # the book has now, and running this again fills any item saved in the
    # minutes between this migration and the deploy.
    conn.execute(text("ALTER TABLE itens_pedidos ADD COLUMN IF NOT EXISTS titulo TEXT"))
    filled = conn.execute(text("""
        UPDATE itens_pedidos SET titulo = livros.titulo
        FROM livros
        WHERE livros.id = itens_pedidos.livro_id AND itens_pedidos.titulo IS NULL
    """)).rowcount
    if filled:
        print(f"Título gravado em {filled} itens de pedidos antigos.")

    # Stock module (step 4). Safe to run again: the 10 starting copies (E3)
    # are given only on the run that creates the table, so a later run never
    # changes a quantity.
    stock_is_new = conn.execute(text("SELECT to_regclass('stock') IS NULL")).scalar()

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS stock (
            book_id INTEGER PRIMARY KEY REFERENCES livros(id) ON DELETE CASCADE,
            quantity INTEGER NOT NULL CHECK (quantity >= 0)
        )
    """))

    if stock_is_new:
        added = conn.execute(text("INSERT INTO stock (book_id, quantity) SELECT id, 10 FROM livros")).rowcount
        print(f"Tabela stock criada: {added} livros com 10 unidades.")

    # Idempotency keys of POST /orders (checkout rules C15 to C18). The key is
    # the primary key, so the database accepts each key only once, even when
    # two requests with the same key arrive at the same time (C17).
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS order_requests (
            idempotency_key TEXT PRIMARY KEY,
            request_hash TEXT NOT NULL,
            order_id INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """))
