import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_home_returns_the_site():
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Livraria Curadoria Brasileira" in response.text


@pytest.mark.parametrize("path", ["/site/style.css", "/site/covers.js", "/site/app.js", "/site/admin.js", "/site/shop.js"])
def test_site_files_are_served(path):
    response = client.get(path)
    assert response.status_code == 200
