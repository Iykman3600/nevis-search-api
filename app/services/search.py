from sqlalchemy.orm import Session

from app.config import Settings
from app.embeddings import Embedder
from app.repositories import clients as clients_repo
from app.repositories import documents as documents_repo
from app.schemas import ClientRead, ClientResult, DocumentRead, DocumentResult, SearchResult
from app.text import normalize


def search(
    session: Session, embedder: Embedder, settings: Settings, query: str
) -> list[SearchResult]:
    # Clients first: substring and cosine scores are on different scales, so they aren't merged.
    clients = _search_clients(session, query, settings.max_results)
    documents = _search_documents(session, embedder, query, settings)
    return [*clients, *documents]


def _search_clients(session: Session, query: str, limit: int) -> list[ClientResult]:
    normalized_query = normalize(query)
    if not normalized_query:
        return []
    return [
        ClientResult(score=score, client=ClientRead.model_validate(client))
        for client, score in clients_repo.search(session, normalized_query, limit)
    ]


def _search_documents(
    session: Session, embedder: Embedder, query: str, settings: Settings
) -> list[DocumentResult]:
    matches = documents_repo.search_by_embedding(
        session, embedder.embed_query(query), settings.min_similarity, settings.max_results
    )
    return [
        DocumentResult(score=round(score, 4), document=DocumentRead.model_validate(document))
        for document, score in matches
    ]
