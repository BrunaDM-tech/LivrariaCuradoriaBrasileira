import pytest
from fastapi.testclient import TestClient

from main import app
from ml_forecast.forecast import forecast_title

client = TestClient(app)


@pytest.fixture
def book(admin_client):
    created = admin_client.post("/books", json={"title": "Forecast Book", "author": "Author", "price": 30.0, "genre": "Romance"}).json()
    yield created
    admin_client.delete(f"/books/{created['id']}")


def test_sales_forecast_without_key_returns_401():
    response = client.get("/reports/sales-forecast")
    assert response.status_code == 401


def test_sales_forecast_has_every_book_sorted(book, admin_client):
    response = admin_client.get("/reports/sales-forecast")
    assert response.status_code == 200

    forecast = response.json()
    assert book["id"] in [entry["book_id"] for entry in forecast]
    predictions = [entry["predicted_sales"] for entry in forecast]
    assert predictions == sorted(predictions, reverse=True)


def test_sales_forecast_matches_terminal_forecast(book, admin_client):
    forecast = admin_client.get("/reports/sales-forecast").json()
    entry = next(entry for entry in forecast if entry["book_id"] == book["id"])

    history, prediction = forecast_title("Forecast Book")
    assert entry["history"] == history
    assert entry["predicted_sales"] == prediction
    assert len(entry["history"]) == 6
