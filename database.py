import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv(Path(__file__).resolve().parent / ".env")

def normalize_database_url(url):
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


engine = create_engine(normalize_database_url(os.environ["DATABASE_URL"]))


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
