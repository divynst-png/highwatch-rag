"""FastAPI route definitions."""

from pathlib import Path
from typing import List

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse

from search.answer_generator import LLMError

from api.schemas import (
    AskRequest,
    AskResponse,
    DocumentSummary,
    StatusResponse,
    SyncDriveRequest,
    SyncLocalRequest,
    SyncResponse,
    UploadResponse,
)

router = APIRouter()
STATIC_INDEX = Path(__file__).resolve().parent.parent / "static" / "index.html"


def _get_service(request: Request):
    return request.app.state.rag_service


@router.get("/", include_in_schema=False)
async def root():
    if STATIC_INDEX.exists():
        return FileResponse(str(STATIC_INDEX))
    return RedirectResponse(url="/docs")


@router.get("/health", tags=["system"])
async def health(request: Request):
    service = _get_service(request)
    return {
        "status": "ok",
        "total_documents": len(service.vector_store.unique_documents()),
        "total_chunks": service.vector_store.total_chunks,
    }


@router.get("/status", response_model=StatusResponse, tags=["system"])
async def status(request: Request):
    return _get_service(request).status()


@router.post("/sync-drive", response_model=SyncResponse, tags=["ingestion"])
async def sync_drive(request: Request, body: SyncDriveRequest = SyncDriveRequest()):
    service = _get_service(request)
    try:
        return await service.sync_drive(
            folder_id=body.folder_id,
            force_full_sync=body.force_full_sync,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Google Drive sync failed: {exc}") from exc


@router.post("/sync-local", response_model=SyncResponse, tags=["ingestion"])
async def sync_local(request: Request, body: SyncLocalRequest = SyncLocalRequest()):
    service = _get_service(request)
    try:
        return await service.sync_local(
            folder_path=body.folder_path,
            source=body.source,
            force_full_sync=body.force_full_sync,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Local sync failed: {exc}") from exc


@router.post("/upload", response_model=UploadResponse, tags=["ingestion"])
async def upload_documents(
    request: Request,
    files: List[UploadFile] = File(...),
    folder: str = Form("Uploads"),
):
    if not files:
        raise HTTPException(status_code=400, detail="Please select at least one file to upload.")

    service = _get_service(request)
    items = []
    for upload in files:
        content = await upload.read()
        items.append({"filename": upload.filename or "untitled", "content": content})

    try:
        return await service.ingest_uploads(items=items, folder=folder)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"File upload failed: {exc}") from exc


@router.post("/ask", response_model=AskResponse, tags=["query"])
async def ask(request: Request, body: AskRequest):
    service = _get_service(request)
    filters = body.filters.to_dict() if body.filters else None
    try:
        return service.ask(
            query=body.query,
            top_k=body.top_k,
            filters=filters,
            include_chunks=body.include_chunks,
        )
    except LLMError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Query failed: {exc}") from exc


@router.get("/documents", response_model=List[DocumentSummary], tags=["query"])
async def list_documents(request: Request):
    return _get_service(request).vector_store.unique_documents()


@router.delete("/cache", tags=["system"])
async def clear_cache(request: Request):
    _get_service(request).cache.clear()
    return {"status": "cache_cleared"}
