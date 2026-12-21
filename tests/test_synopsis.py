import pytest
from fastapi.testclient import TestClient

import main
from main import app
from ml_forecast.synopsis import UNAVAILABLE, generate_synopsis

client = TestClient(app)


@pytest.fixture
def book(admin_client):
    created = admin_client.post("/books", json={"title": "Synopsis Book", "author": "Author", "price": 30.0, "genre": "Romance"}).json()
    yield created
    main.synopsis_cache.pop(created["id"], None)
    admin_client.delete(f"/books/{created['id']}")


@pytest.fixture
def fake_synopsis(monkeypatch):
    # Never calls the real Anthropic API in tests
    calls = []

    def fake(title, author):
        calls.append(title)
        return f"Sinopse de {title}, de {author}."

    monkeypatch.setattr(main, "generate_synopsis", fake)
    return calls


def test_synopsis_returns_text_for_the_book(book, fake_synopsis):
    response = client.get(f"/books/{book['id']}/synopsis")
    assert response.status_code == 200
    assert response.json() == {"book_id": book["id"], "synopsis": "Sinopse de Synopsis Book, de Author."}


def test_synopsis_is_generated_only_once(book, fake_synopsis):
    client.get(f"/books/{book['id']}/synopsis")
    client.get(f"/books/{book['id']}/synopsis")
    assert fake_synopsis == ["Synopsis Book"]


def test_synopsis_of_unknown_book_returns_404(fake_synopsis):
    response = client.get("/books/999999/synopsis")
    assert response.status_code == 404
    assert fake_synopsis == []


def test_unavailable_synopsis_is_not_cached(book, monkeypatch):
    monkeypatch.setattr(main, "generate_synopsis", lambda title, author: UNAVAILABLE)
    response = client.get(f"/books/{book['id']}/synopsis")
    assert response.json()["synopsis"] == UNAVAILABLE
    assert book["id"] not in main.synopsis_cache


def test_generate_synopsis_without_api_key_is_unavailable(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert generate_synopsis("Dom Casmurro", "Machado de Assis") == UNAVAILABLE
