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

def insert_book(title, author, price, genre):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO livros (titulo, autor, preco, genero) VALUES (?, ?, ?, ?)",
        (title, author, price, genre)
    )
    conn.commit()
    book_id = cursor.lastrowid
    cursor.execute("SELECT * FROM livros WHERE id = ?", (book_id,))
    book = cursor.fetchone()
    conn.close()
    return book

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
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE genero = ? COLLATE NOCASE",
        (genre,)
    )
    books = cursor.fetchall()
    conn.close()
    return books


def list_books_by_max_price(max_price):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE preco <= ?",
        (max_price,)
    )
    books = cursor.fetchall()
    conn.close()
    return books


def list_books_by_min_price(min_price):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE preco >= ?",
        (min_price,)
    )
    books = cursor.fetchall()
    conn.close()
    return books


def search_books(genre=None, min_price=None, max_price=None, title=None):
    query = "SELECT * FROM livros WHERE 1=1"
    params = []

    if genre is not None:
        query += " AND genero = ? COLLATE NOCASE"
        params.append(genre)
    if min_price is not None:
        query += " AND preco >= ?"
        params.append(min_price)
    if max_price is not None:
        query += " AND preco <= ?"
        params.append(max_price)
    if title is not None:
        query += " AND titulo LIKE ?"
        params.append(f"%{title}%")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(query, params)
    books = cursor.fetchall()
    conn.close()
    return books


def find_book_by_id(book_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM livros WHERE id = ?", (book_id,))
    book = cursor.fetchone()
    conn.close()
    return book

def update_book(book_id, title, author, price, genre):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE livros SET titulo = ?, autor = ?, preco = ?, genero = ? WHERE id = ?",
        (title, author, price, genre, book_id)
    )
    conn.commit()
    conn.close()
    return find_book_by_id(book_id)

def remove_book(book_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()
    conn.close()
    

if __name__ == "__main__":
    for book in list_books():
        print(book)