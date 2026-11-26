from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import StringConstraints

from app.api.deps import EmbedderDep, SessionDep, SettingsDep
from app.schemas import SearchResult
from app.services import search as search_service

router = APIRouter(tags=["search"])

SearchQuery = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    Query(description="Free text: client name/email/description, or what a document is about."),
]


@router.get("/search")
def search(
    q: SearchQuery, session: SessionDep, embedder: EmbedderDep, settings: SettingsDep
) -> list[SearchResult]:
    return search_service.search(session, embedder, settings, q)
