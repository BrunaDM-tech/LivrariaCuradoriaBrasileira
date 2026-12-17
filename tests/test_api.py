from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_book_with_empty_title_returns_422(admin_client):
    book = {"title": "", "author": "Author", "price": 30.0, "genre": "Romance"}
    response = admin_client.post("/books", json=book)
    assert response.status_code == 422


def test_create_book_with_zero_price_returns_422(admin_client):
    book = {"title": "Book", "author": "Author", "price": 0, "genre": "Romance"}
    response = admin_client.post("/books", json=book)
    assert response.status_code == 422


def test_min_price_greater_than_max_price_returns_400():
    response = client.get("/books", params={"min_price": 50, "max_price": 10})
    assert response.status_code == 400


def test_get_nonexistent_book_returns_404():
    response = client.get("/books/999999")
    assert response.status_code == 404


def test_book_full_lifecycle(admin_client):
    # 1. Create
    book = {"title": "Test Book", "author": "Author", "price": 25.0, "genre": "Romance"}
    response = admin_client.post("/books", json=book)
    assert response.status_code == 201
    book_id = response.json()["id"]

    # 2. Get by id
    response = client.get(f"/books/{book_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Test Book"

    # 3. Update
    updated_book = {"title": "Edited Book", "author": "Author", "price": 30.0, "genre": "Romance"}
    response = admin_client.put(f"/books/{book_id}", json=updated_book)
    assert response.status_code == 200
    assert response.json()["title"] == "Edited Book"

    # 4. Delete
    response = admin_client.delete(f"/books/{book_id}")
    assert response.status_code == 204

    # 5. Check that it is gone
    response = client.get(f"/books/{book_id}")
    assert response.status_code == 404
