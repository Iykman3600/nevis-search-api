from typing import Any

from fastapi.testclient import TestClient


def client_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@neviswealth.com",
        "description": "Long-term client focused on retirement planning.",
        "social_links": ["https://www.linkedin.com/in/johndoe"],
    }
    return payload | overrides


def create_client(api: TestClient, **overrides: Any) -> dict[str, Any]:
    response = api.post("/clients", json=client_payload(**overrides))
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body
