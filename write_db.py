from sqlalchemy import text

from database import engine

books = [
    ("Ponciá Vicêncio", "Conceição Evaristo", 39.90, "Literatura Brasileira"),
    ("Gabriela, Cravo e Canela", "Jorge Amado", 44.90, "Romance"),
    ("Grande Sertão: Veredas", "Guimarães Rosa", 49.90, "Romance Regional"),
    ("Tudo é Rio", "Carla Madeira", 34.90, "Romance Contemporâneo"),
    ("A Hora da Estrela", "Clarice Lispector", 29.90, "Literatura Brasileira"),
]

with engine.begin() as conn:
    total = conn.execute(text("SELECT COUNT(*) FROM livros")).scalar()

    if total > 0:
        print(f"A tabela já tem {total} livros. Nada foi alterado.")
    else:
        conn.execute(
            text(
                "INSERT INTO livros (titulo, autor, preco, genero) "
                "VALUES (:titulo, :autor, :preco, :genero)"
            ),
            [
                {"titulo": t, "autor": a, "preco": p, "genero": g}
                for t, a, p, g in books
            ],
        )
        print("Livros inseridos!")