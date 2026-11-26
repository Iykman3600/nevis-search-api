import uuid

import pytest
from fastapi.testclient import TestClient

from tests.api.factories import create_client, create_document, document_payload


def test_create_document_returns_document_with_summary(api: TestClient) -> None:
    client = create_client(api)

    body = create_document(api, client["id"])

    assert body["client_id"] == client["id"]
    assert body["title"] == "Utility bill"
    assert body["summary"].startswith("Electricity bill for March 2024.")
    assert "embedding" not in body


def test_document_for_unknown_client_returns_404(api: TestClient) -> None:
    response = api.post(f"/clients/{uuid.uuid4()}/documents", json=document_payload())

    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_document_for_malformed_client_id_returns_422(api: TestClient) -> None:
    response = api.post("/clients/not-a-uuid/documents", json=document_payload())

    assert response.status_code == 422


@pytest.mark.parametrize("overrides", [{"title": "  "}, {"content": ""}, {"title": "x" * 201}])
def test_invalid_document_is_rejected(api: TestClient, overrides: dict[str, str]) -> None:
    client = create_client(api)

    response = api.post(f"/clients/{client['id']}/documents", json=document_payload(**overrides))

    assert response.status_code == 422
