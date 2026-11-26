import uuid

from sqlalchemy.orm import Session

from app.embeddings import Embedder
from app.errors import ClientNotFoundError
from app.models import Document
from app.repositories import clients as clients_repo
from app.repositories import documents as documents_repo
from app.schemas import DocumentCreate
from app.summary import summarize


def create_document(
    session: Session, embedder: Embedder, client_id: uuid.UUID, data: DocumentCreate
) -> Document:
    if clients_repo.get(session, client_id) is None:
        raise ClientNotFoundError(client_id)
    document = Document(
        client_id=client_id,
        title=data.title,
        content=data.content,
        summary=summarize(data.content),
        embedding=embedder.embed_passage(f"{data.title}\n{data.content}"),
    )
    documents_repo.add(session, document)
    session.commit()
    return document
