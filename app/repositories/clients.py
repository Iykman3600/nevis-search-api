import uuid

from sqlalchemy.orm import Session

from app.models import Client


def add(session: Session, client: Client) -> Client:
    session.add(client)
    session.flush()
    return client


def get(session: Session, client_id: uuid.UUID) -> Client | None:
    return session.get(Client, client_id)
