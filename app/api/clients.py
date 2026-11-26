from fastapi import APIRouter, status

from app.api.deps import SessionDep
from app.schemas import ClientCreate, ClientRead
from app.services import clients as clients_service

router = APIRouter(prefix="/clients", tags=["clients"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_409_CONFLICT: {"description": "Email already registered"}},
)
def create_client(payload: ClientCreate, session: SessionDep) -> ClientRead:
    client = clients_service.create_client(session, payload)
    return ClientRead.model_validate(client)
