from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    

def test_criar_livro_com_titulo_vazio_da_422():
    livro = {"title": "", "author": "Autora", "price": 30.0, "genre": "Romance"}
    response = client.post("/books", json=livro)
    assert response.status_code == 422


def test_criar_livro_com_preco_zero_da_422():
    livro = {"title": "Livro", "author": "Autora", "price": 0, "genre": "Romance"}
    response = client.post("/books", json=livro)
    assert response.status_code == 422


def test_preco_minimo_maior_que_maximo_da_400():
    response = client.get("/books", params={"min_price": 50, "max_price": 10})
    assert response.status_code == 400


def test_buscar_livro_que_nao_existe_da_404():
    response = client.get("/books/999999")
    assert response.status_code == 404


def test_ciclo_completo_de_um_livro():
    # 1. Cria
    livro = {"title": "Livro Teste", "author": "Autora", "price": 25.0, "genre": "Romance"}
    response = client.post("/books", json=livro)
    assert response.status_code == 201
    livro_id = response.json()["id"]

    # 2. Busca pelo id
    response = client.get(f"/books/{livro_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Livro Teste"

    # 3. Atualiza
    livro_atualizado = {"title": "Livro Editado", "author": "Autora", "price": 30.0, "genre": "Romance"}
    response = client.put(f"/books/{livro_id}", json=livro_atualizado)
    assert response.status_code == 200
    assert response.json()["title"] == "Livro Editado"

    # 4. Apaga
    response = client.delete(f"/books/{livro_id}")
    assert response.status_code == 204

    # 5. Confere que sumiu
    response = client.get(f"/books/{livro_id}")
    assert response.status_code == 404