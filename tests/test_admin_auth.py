from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

BOOK = {"title": "Book", "author": "Author", "price": 30.0, "genre": "Romance"}


def test_create_book_without_key_returns_401():
    response = client.post("/books", json=BOOK)
    assert response.status_code == 401


def test_create_book_with_wrong_key_returns_401():
    response = client.post("/books", json=BOOK, headers={"X-API-Key": "wrong-key"})
    assert response.status_code == 401


def test_update_book_without_key_returns_401():
    response = client.put("/books/999999", json=BOOK)
    assert response.status_code == 401


def test_delete_book_without_key_returns_401():
    response = client.delete("/books/999999")
    assert response.status_code == 401


def test_list_books_does_not_need_key():
    response = client.get("/books")
    assert response.status_code == 200


def test_admin_route_returns_503_when_server_has_no_key(monkeypatch):
    monkeypatch.delenv("ADMIN_API_KEY")
    response = client.post("/books", json=BOOK, headers={"X-API-Key": "any-key"})
    assert response.status_code == 503
