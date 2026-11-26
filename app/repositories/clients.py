import uuid

from sqlalchemy import ColumnElement, SQLColumnExpression, case, func, or_, select
from sqlalchemy.orm import Session

from app.models import Client


def add(session: Session, client: Client) -> Client:
    session.add(client)
    session.flush()
    return client


def get(session: Session, client_id: uuid.UUID) -> Client | None:
    return session.get(Client, client_id)


NAME_OR_EMAIL_SCORE = 1.0
DESCRIPTION_SCORE = 0.5


def search(session: Session, normalized_query: str, limit: int) -> list[tuple[Client, float]]:
    pattern = f"%{normalized_query}%"
    matches_identity = or_(
        _normalized(Client.first_name + Client.last_name).like(pattern),
        _normalized(Client.email).like(pattern),
    )
    matches_description = _normalized(func.coalesce(Client.description, "")).like(pattern)
    score = case((matches_identity, NAME_OR_EMAIL_SCORE), else_=DESCRIPTION_SCORE)
    statement = (
        select(Client, score)
        .where(or_(matches_identity, matches_description))
        .order_by(score.desc(), Client.last_name, Client.first_name)
        .limit(limit)
    )
    return [(client, float(match_score)) for client, match_score in session.execute(statement)]


def _normalized(column: SQLColumnExpression[str]) -> ColumnElement[str]:
    """SQL twin of app.text.normalize, so both sides compare the same way."""
    return func.regexp_replace(func.lower(column), "[^a-z0-9]", "", "g")
