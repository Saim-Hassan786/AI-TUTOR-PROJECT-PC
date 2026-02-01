import pytest
from fastapi.testclient import TestClient
from src.backend.app.main import app

def test_simple_root(): # No longer async
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"hello": "World"}
