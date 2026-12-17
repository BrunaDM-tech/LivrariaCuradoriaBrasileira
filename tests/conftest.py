import os

import pytest
from fastapi.testclient import TestClient

TEST_ADMIN_KEY = "test-admin-key"

os.environ["ADMIN_API_KEY"] = TEST_ADMIN_KEY

from main import app  # noqa: E402


@pytest.fixture
def admin_client():
    return TestClient(app, headers={"X-API-Key": TEST_ADMIN_KEY})
