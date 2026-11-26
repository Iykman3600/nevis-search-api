from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import EmailAlreadyExistsError
from app.models import Client
from app.repositories import clients as clients_repo
from app.schemas import ClientCreate


def create_client(session: Session, data: ClientCreate) -> Client:
    client = Client(**data.model_dump())
    try:
        clients_repo.add(session, client)
    except IntegrityError as exc:  # the unique index on email is the source of truth
        session.rollback()
        raise EmailAlreadyExistsError(data.email) from exc
    session.commit()
    return client
