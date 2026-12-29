"""FastAPI application entrypoint for Highwatch RAG over Google Drive."""

from contextlib import asynccontextmanager
import logging
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from api.service import RAGService
from config import Settings, get_settings


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    app_settings = settings or get_settings()

    logging.basicConfig(
        level=getattr(logging, app_settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.rag_service = RAGService(app_settings)
        yield

    app = FastAPI(
        title=app_settings.app_name,
        description=(
            "RAG system that connects to Google Drive, parses & chunks PDF/DOCX/TXT/Google Docs, "
            "generates embeddings, indexes them in FAISS with metadata filtering & incremental sync, "
            "and answers grounded questions via POST /ask."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Pre-initialize service so tests or direct ASGI usage without lifespan also work cleanly
    app.state.rag_service = RAGService(app_settings)
    app.include_router(router)
    return app


app = create_app()
