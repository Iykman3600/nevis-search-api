from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.api.factories import create_client, create_document


def search(api: TestClient, query: str) -> list[dict[str, Any]]:
    response = api.get("/search", params={"q": query})
    assert response.status_code == 200, response.text
    results: list[dict[str, Any]] = response.json()
    return results


def of_type(results: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    return [result for result in results if result["type"] == kind]


def test_company_name_finds_client_by_email_domain(api: TestClient) -> None:
    create_client(api)
    create_client(api, first_name="Ana", last_name="Silva", email="ana@example.com")

    results = search(api, "NevisWealth")

    assert [r["client"]["email"] for r in results] == ["john.doe@neviswealth.com"]
    assert results[0] == results[0] | {"type": "client", "score": 1.0}


@pytest.mark.parametrize("query", ["john doe", "JohnDoe", "Doe", "john.doe@"])
def test_name_and_email_variants_find_client(api: TestClient, query: str) -> None:
    create_client(api)

    assert len(of_type(search(api, query), "client")) == 1


def test_email_match_ranks_above_description_match(api: TestClient) -> None:
    create_client(
        api,
        first_name="Ana",
        last_name="Silva",
        email="ana@example.com",
        description="Referred by a partner at Nevis Wealth.",
    )
    create_client(api)

    clients = of_type(search(api, "neviswealth"), "client")

    assert [c["client"]["first_name"] for c in clients] == ["John", "Ana"]
    assert [c["score"] for c in clients] == [1.0, 0.5]


def test_document_search_returns_related_document_only(api: TestClient) -> None:
    client = create_client(api)
    create_document(api, client["id"])
    create_document(api, client["id"], title="Investment policy", content="Sixty percent equities.")

    documents = of_type(search(api, "electricity bill"), "document")

    assert [d["document"]["title"] for d in documents] == ["Utility bill"]
    assert 0 < documents[0]["score"] <= 1
    assert "summary" in documents[0]["document"]


def test_clients_are_listed_before_documents(api: TestClient) -> None:
    client = create_client(api)
    create_document(api, client["id"], title="John Doe passport", content="Passport copy.")

    results = search(api, "john doe")

    assert [r["type"] for r in results] == ["client", "document"]


def test_client_without_documents_is_found(api: TestClient) -> None:
    create_client(api)

    assert of_type(search(api, "john"), "document") == []
    assert len(of_type(search(api, "john"), "client")) == 1


def test_no_match_returns_empty_list(api: TestClient) -> None:
    client = create_client(api)
    create_document(api, client["id"])

    assert search(api, "zebra") == []


@pytest.mark.parametrize("query", ["%", "_", "'; DROP TABLE clients; --"])
def test_wildcards_and_sql_are_treated_as_plain_text(api: TestClient, query: str) -> None:
    create_client(api)

    assert of_type(search(api, query), "client") == []
    assert len(of_type(search(api, "john"), "client")) == 1


@pytest.mark.parametrize("params", [{}, {"q": ""}, {"q": "   "}, {"q": "x" * 201}])
def test_invalid_query_is_rejected(api: TestClient, params: dict[str, str]) -> None:
    assert api.get("/search", params=params).status_code == 422


@pytest.mark.semantic
def test_address_proof_finds_utility_bill_with_real_model(real_model_api: TestClient) -> None:
    client = create_client(real_model_api)
    create_document(
        real_model_api,
        client["id"],
        title="Utility bill",
        content="Electricity bill from City Power for March 2024, issued to John Doe "
        "at 12 Lake Road, Zurich. Amount due: CHF 84.20.",
    )
    create_document(
        real_model_api,
        client["id"],
        title="Investment policy",
        content="Target allocation 60% equities, 40% bonds, moderate risk tolerance.",
    )

    titles = [
        d["document"]["title"] for d in of_type(search(real_model_api, "address proof"), "document")
    ]

    assert titles == ["Utility bill"]
