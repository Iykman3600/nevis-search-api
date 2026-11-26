from sqlalchemy.orm import Session

from app.models import Document


def add(session: Session, document: Document) -> Document:
    session.add(document)
    session.flush()
    return document
