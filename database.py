import sqlite3

DB_NAME = 'bookstore.db'


def count_books_by_category():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT categoria.titulo, COUNT(*) AS quantidade
        FROM livros
        JOIN categoria ON livros.categoria_id = categoria.id
        GROUP BY categoria.titulo
    """)
    result = cursor.fetchall()
    conn.close()
    return result

def add_book(title, author, price, genre):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO livros (titulo, autor, preco, genero) VALUES (?, ?, ?, ?)",
        (title, author, price, genre)
    )
    conn.commit()
    conn.close()


def find_book_by_title(title):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE titulo LIKE ?",
        (f"%{title}%",)
    )
    result = cursor.fetchall()
    conn.close()
    return result


def update_price(book_id, new_price):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE livros SET preco = ? WHERE id = ?",
        (new_price, book_id)
    )
    conn.commit()
    conn.close()


def remove_book(book_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM livros WHERE id = ?",
        (book_id,)
    )
    conn.commit()
    conn.close()


def list_books():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM livros")
    books = cursor.fetchall()
    conn.close()
    return books


def list_books_by_genre(genre):
    conn = sqlite3.connect('DB_NAME')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE genero = ? COLLATE NOCASE",
        (genre,)
    )
    books = cursor.fetchall()
    conn.close()
    return books


def list_books_by_max_price(max_price):
    conn = sqlite3.connect('DB_NAME')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE preco <= ?",
        (max_price,)
    )
    books = cursor.fetchall()
    conn.close()
    return books


def list_books_by_min_price(min_price):
    conn = sqlite3.connect('DB_NAME')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE preco >= ?",
        (min_price,)
    )
    books = cursor.fetchall()
    conn.close()
    return books


if __name__ == "__main__":
    for book in list_books():
        print(book)