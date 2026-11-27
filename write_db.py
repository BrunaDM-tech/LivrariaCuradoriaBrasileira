import sqlite3

from database import DB_NAME

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

books = [
    ("Ponciá Vicêncio", "Conceição Evaristo", 39.90, "Literatura Brasileira"),
    ("Gabriela, Cravo e Canela", "Jorge Amado", 44.90, "Romance"),
    ("Grande Sertão: Veredas", "Guimarães Rosa", 49.90, "Romance Regional"),
    ("Tudo é Rio", "Carla Madeira", 34.90, "Romance Contemporâneo"),
    ("A Hora da Estrela", "Clarice Lispector", 29.90, "Literatura Brasileira"),
]

cursor.execute("SELECT COUNT(*) FROM livros")
total = cursor.fetchone()[0]

if total > 0:
    print(f"A tabela já tem {total} livros. Nada foi alterado.")
else:
    cursor.executemany(
        "INSERT INTO livros (titulo, autor, preco, genero) VALUES (?, ?, ?, ?)",
        books
    )
    conn.commit()
    print("Livros inseridos!")

conn.close()