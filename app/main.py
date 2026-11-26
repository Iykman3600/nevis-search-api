from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import clients, documents, health, search
from app.config import Settings, get_settings
from app.db import create_db_engine, create_session_factory, init_db
from app.embeddings import Embedder, FastEmbedEmbedder
from app.errors import register_error_handlers


def create_app(settings: Settings | None = None, embedder: Embedder | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_db_engine(settings.database_url)
        init_db(engine)
        app.state.settings = settings
        app.state.session_factory = create_session_factory(engine)
        app.state.embedder = embedder or FastEmbedEmbedder(settings.embedding_model)
        yield
        engine.dispose()

    app = FastAPI(title="Nevis Search API", version="0.1.0", lifespan=lifespan)
    app.include_router(health.router)
    app.include_router(clients.router)
    app.include_router(documents.router)
    app.include_router(search.router)
    register_error_handlers(app)
    return app


app = create_app()
