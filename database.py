import sqlite3

def contar_livros_por_categoria():
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT categoria.titulo, COUNT(*) AS quantidade
        FROM livros
        JOIN categoria ON livros.categoria_id = categoria.id
        GROUP BY categoria.titulo
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado

def adicionar_livro(titulo, autor, preco, genero):
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO livros (titulo, autor, preco, genero) VALUES (?, ?, ?, ?)",
        (titulo, autor, preco, genero)
    )
    conn.commit()
    conn.close()


def buscar_livro_por_titulo(titulo):
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE titulo LIKE ?",
        (f"%{titulo}%",)
    )
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def atualizar_preco(livro_id, novo_preco):
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE livros SET preco = ? WHERE id = ?",
        (novo_preco, livro_id)
    )
    conn.commit()
    conn.close()


def remover_livro(livro_id):
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM livros WHERE id = ?",
        (livro_id,)
    )
    conn.commit()
    conn.close()

def listar_livros():
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM livros")
    livros = cursor.fetchall()
    conn.close()
    return livros

def listar_livros_por_genero(genero):
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE genero = ? COLLATE NOCASE",
        (genero,)
    )
    livros = cursor.fetchall()
    conn.close()
    return livros


def listar_livros_por_preco_maximo(preco_max):
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE preco <= ?",
        (preco_max,)
    )
    livros = cursor.fetchall()
    conn.close()
    return livros


def listar_livros_por_preco_minimo(preco_min):
    conn = sqlite3.connect('Livraria.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM livros WHERE preco >= ?",
        (preco_min,)
    )
    livros = cursor.fetchall()
    conn.close()
    return livros

if __name__ == "__main__":
    for livro in listar_livros():
        print(livro)
    