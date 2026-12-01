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
    