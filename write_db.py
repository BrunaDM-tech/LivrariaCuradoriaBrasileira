import sqlite3

conn = sqlite3.connect('Livraria.db')
cursor = conn.cursor()

livros = [
    ("Ponciá Vicêncio", "Conceição Evaristo", 39.90, "Literatura Brasileira"),
    ("Gabriela, Cravo e Canela", "Jorge Amado", 44.90, "Romance"),
    ("Grande Sertão: Veredas", "Guimarães Rosa", 49.90, "Romance Regional"),
    ("Tudo é Rio", "Carla Madeira", 34.90, "Romance Contemporâneo"),
    ("A Hora da Estrela", "Clarice Lispector", 29.90, "Literatura Brasileira"),
]

cursor.execute("DELETE FROM livros")
cursor.executemany(
    "INSERT INTO livros (titulo, autor, preco, genero) VALUES (?, ?, ?, ?)",
    livros
)

conn.commit()
conn.close()
print("Livros inseridos!")