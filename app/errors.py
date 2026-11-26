import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class ClientNotFoundError(Exception):
    def __init__(self, client_id: uuid.UUID) -> None:
        super().__init__(f"Client {client_id} not found")


class EmailAlreadyExistsError(Exception):
    def __init__(self, email: str) -> None:
        super().__init__(f"A client with email {email} already exists")


ExceptionHandler = Callable[[Request, Exception], Awaitable[JSONResponse]]


def _respond_with(status_code: int) -> ExceptionHandler:
    async def handler(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=status_code, content={"detail": str(exc)})

    return handler


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ClientNotFoundError, _respond_with(status.HTTP_404_NOT_FOUND))
    app.add_exception_handler(EmailAlreadyExistsError, _respond_with(status.HTTP_409_CONFLICT))
