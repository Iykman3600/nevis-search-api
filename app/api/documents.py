import uuid

from fastapi import APIRouter, status

from app.api.deps import EmbedderDep, SessionDep
from app.schemas import DocumentCreate, DocumentRead
from app.services import documents as documents_service

router = APIRouter(prefix="/clients/{client_id}/documents", tags=["documents"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Client not found"}},
)
def create_document(
    client_id: uuid.UUID, payload: DocumentCreate, session: SessionDep, embedder: EmbedderDep
) -> DocumentRead:
    document = documents_service.create_document(session, embedder, client_id, payload)
    return DocumentRead.model_validate(document)
