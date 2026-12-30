"""Pydantic schemas for the Highwatch RAG FastAPI service."""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class SyncDriveRequest(BaseModel):
    folder_id: Optional[str] = Field(
        default=None,
        description="Google Drive folder ID. Falls back to GOOGLE_DRIVE_FOLDER_ID env var if omitted.",
    )
    force_full_sync: bool = Field(
        default=False,
        description="If true, re-downloads and re-indexes all files instead of incremental diffing.",
    )


class SyncLocalRequest(BaseModel):
    folder_path: str = Field(
        default="data/nimbus_sample_data/drive_upload",
        description="Local directory path to ingest using the same incremental RAG pipeline.",
    )
    source: str = Field(
        default="local",
        description="Source label stored in chunk metadata (e.g. 'local' or 'gdrive').",
    )
    force_full_sync: bool = Field(
        default=False,
        description="If true, re-indexes all files instead of skipping unchanged files.",
    )


class FileSyncError(BaseModel):
    file_name: str
    doc_id: str
    reason: str


class UploadedFileResult(BaseModel):
    file_name: str
    doc_id: str
    folder: str
    chunks_indexed: int


class UploadResponse(BaseModel):
    status: str
    uploaded: List[UploadedFileResult] = Field(default_factory=list)
    failed: List[FileSyncError] = Field(default_factory=list)
    total_documents: int = 0
    total_chunks: int = 0
    duration_seconds: float = 0.0


class SyncResponse(BaseModel):
    status: str
    source: str
    added: int = 0
    modified: int = 0
    renamed: int = 0
    deleted: int = 0
    skipped_unchanged: int = 0
    unsupported: int = 0
    excluded: int = 0
    failed: List[FileSyncError] = Field(default_factory=list)
    total_documents: int = 0
    total_chunks: int = 0
    duration_seconds: float = 0.0


class AskFilters(BaseModel):
    source: Optional[str] = Field(default=None, description="Filter by source (e.g. 'gdrive', 'local').")
    folder: Optional[str] = Field(default=None, description="Filter by folder prefix (e.g. 'Policies', 'HR').")
    file_name: Optional[str] = Field(default=None, description="Filter by exact file name.")
    file_type: Optional[str] = Field(default=None, description="Filter by extension (e.g. '.pdf', '.docx', '.txt').")

    def to_dict(self) -> Dict[str, str]:
        return {
            k: v
            for k, v in {
                "source": self.source,
                "folder": self.folder,
                "file_name": self.file_name,
                "file_type": self.file_type,
            }.items()
            if v
        }


class AskRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural-language question over indexed documents.")
    top_k: Optional[int] = Field(default=None, ge=1, le=20, description="Number of chunks to retrieve.")
    filters: Optional[AskFilters] = Field(default=None, description="Optional metadata filters.")
    include_chunks: bool = Field(default=False, description="Include retrieved chunk snippets and scores.")


class RetrievedChunk(BaseModel):
    chunk_id: str
    doc_id: str
    file_name: str
    source: str
    folder: str
    file_type: str
    chunk_index: int
    score: float
    text: str


class AskResponse(BaseModel):
    answer: str
    sources: List[str]
    provider_used: str = ""
    cached: bool = False
    latency_ms: float = 0.0
    chunks: Optional[List[RetrievedChunk]] = None


class DocumentSummary(BaseModel):
    doc_id: str
    file_name: str
    source: str
    file_type: str
    folder: str
    modified_time: str
    chunk_count: int


class StatusResponse(BaseModel):
    app_name: str
    embedding_provider: str
    embedding_model: str
    llm_provider: str
    total_documents: int
    total_chunks: int
    cache_enabled: bool
    cache_stats: Dict[str, int]
