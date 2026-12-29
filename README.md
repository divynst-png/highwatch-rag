# Highwatch RAG over Google Drive

An end-to-end **Retrieval-Augmented Generation (RAG)** service built with **FastAPI**, **Google Drive API**, **SentenceTransformers**, and **FAISS**. It connects to a Google Drive folder (via Service Account or OAuth2), recursively ingests PDFs, DOCX files, TXT/MD files, and native Google Docs, tracks incremental changes (add / edit / rename / delete), caches repeated queries, supports metadata filtering, and returns grounded answers with source citations.

## Architecture

```mermaid
flowchart LR
    Drive["Google Drive / Local Folder"] --> Connector["connectors/google_drive.py<br/>(OAuth2 / Service Account + Diff)"]
    Connector --> Loader["processing/document_loader.py<br/>(PDF, DOCX, TXT/MD, Google Docs)"]
    Loader --> Cleaner["processing/text_cleaner.py<br/>(Unicode, hyphen & whitespace norm)"]
    Cleaner --> Chunker["processing/chunker.py<br/>(Paragraph/sentence-aware + overlap)"]
    Chunker --> Embedder["embedding/embedder.py<br/>(SentenceTransformers / OpenAI / hash)"]
    Embedder --> Store["search/vector_store.py<br/>(Persistent FAISS IndexFlatIP + metadata)"]
    Query["POST /ask"] --> Cache["QueryCache (LRU + TTL)"]
    Cache --> Retriever["search/retriever.py<br/>(Semantic search + metadata filters)"]
    Store --> Retriever
    Retriever --> Answer["search/answer_generator.py<br/>(OpenAI / Gemini / Ollama / extractive)"]
    Answer --> Response["Answer + Sources"]
```

### Project Structure

```text
highwatch-rag/
├── main.py                      # FastAPI entrypoint
├── config.py                    # Environment-based settings
├── requirements.txt             # Python dependencies
├── .env.example                 # Configuration template
├── Dockerfile                   # Container image
├── docker-compose.yml           # Compose setup
├── connectors/
│   └── google_drive.py          # Recursive Drive sync + diff (add/edit/rename/delete)
├── processing/
│   ├── document_loader.py       # PDF, DOCX, TXT/MD (encoding fallback), metadata
│   ├── text_cleaner.py          # Text normalization
│   └── chunker.py               # Paragraph/sentence-aware overlapping chunker
├── embedding/
│   └── embedder.py              # Batch embeddings (SentenceTransformers / OpenAI / local_hash)
├── search/
│   ├── vector_store.py          # Persistent FAISS store with CRUD + metadata filters
│   ├── retriever.py             # Semantic retrieval + LRU/TTL query cache
│   └── answer_generator.py      # Grounded LLM answering (OpenAI / Gemini / Ollama / fallback)
├── api/
│   ├── schemas.py               # Pydantic request/response models
│   ├── service.py               # Async pipeline orchestration
│   └── routes.py                # HTTP endpoints
└── tests/
    ├── test_processing.py
    ├── test_chunking.py
    ├── test_retrieval.py
    └── test_api.py
```

## Key Features

- **Google Drive Integration (`POST /sync-drive`)**: Supports both **Service Account** and **OAuth2** authentication, recursively traverses subfolders, and exports native Google Docs to `.docx` to preserve tables and formatting.
- **Local Sync Mode (`POST /sync-local`)**: Runs the exact same incremental pipeline on a local folder for fast evaluation without Drive credentials.
- **Incremental Sync**: Persists `storage/sync_state.json` to detect new, modified, renamed (metadata updated in-place without re-embedding), and deleted/trashed files.
- **Robust Document Processing**: Handles PDFs, DOCX (paragraphs + tables), TXT/MD with automatic encoding detection (`charset-normalizer` for Latin-1/CP1252 files), and safely skips/reports edge cases (encrypted PDFs, corrupt PDFs, empty files, scanned image PDFs needing OCR, unsupported types like PNG).
- **Semantic Chunking**: Paragraph- and sentence-aware chunker (`CHUNK_SIZE_WORDS=220`, `CHUNK_OVERLAP_WORDS=40`) with deterministic `chunk_id`s and full metadata (`doc_id`, `file_name`, `source`, `folder`, `file_type`, `modified_time`, `content_hash`).
- **Batch Embeddings & Persistent FAISS**: L2-normalized vectors in `faiss.IndexFlatIP` (cosine similarity) persisted to `storage/index/`.
- **Metadata Filtering**: Filter `/ask` queries by `source`, `folder` (prefix-aware), `file_name`, or `file_type`.
- **Query Caching**: In-memory LRU cache with configurable TTL, automatically invalidated whenever a sync adds, modifies, renames, or deletes documents.
- **Flexible LLM Layer**: Uses OpenAI (or compatible API), Gemini, or Ollama when configured, and falls back gracefully to a grounded extractive answerer when no API key is set.
- **Async Pipeline**: Sync operations run off the event loop via `asyncio.to_thread` protected by an `asyncio.Lock`.

## Setup

### 1. Create virtual environment & install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` to configure:
- `GOOGLE_DRIVE_FOLDER_ID`: Folder ID from your Drive URL (`https://drive.google.com/drive/folders/<FOLDER_ID>`).
- `GOOGLE_AUTH_MODE`: `service_account` (default) or `oauth`.
  - For **Service Account**: save key JSON to `credentials/service_account.json` and share the Drive folder with the service account email (Viewer access).
  - For **OAuth2**: save OAuth client JSON to `credentials/client_secret.json`.
- `EMBEDDING_PROVIDER`: `sentence_transformers` (default: `all-MiniLM-L6-v2`), `openai`, or `local_hash` (fast offline mode).
- `LLM_PROVIDER`: `auto` (default), `openai`, `gemini`, `ollama`, or `extractive`.

### 3. Run the API server

```bash
uvicorn main:app --reload
```

Interactive OpenAPI docs: `http://localhost:8000/docs`

### 4. Run with Docker

```bash
docker compose up --build
```

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check and index counts |
| `GET` | `/status` | Active providers, doc/chunk counts, cache stats |
| `POST` | `/sync-drive` | Incrementally sync a Google Drive folder |
| `POST` | `/sync-local` | Incrementally sync a local folder |
| `POST` | `/ask` | Ask a grounded question with optional metadata filters |
| `GET` | `/documents` | List all indexed documents and chunk counts |
| `DELETE` | `/cache` | Clear the query cache |

### Example Requests

#### Sync Google Drive
```bash
curl -X POST http://localhost:8000/sync-drive \
  -H "Content-Type: application/json" \
  -d '{"folder_id": "YOUR_DRIVE_FOLDER_ID", "force_full_sync": false}'
```

#### Sync Local Sample Data
```bash
curl -X POST http://localhost:8000/sync-local \
  -H "Content-Type: application/json" \
  -d '{"folder_path": "data/nimbus_sample_data/drive_upload", "source": "local"}'
```

#### Ask a Question (with optional filters)
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How many earned leaves does an intern get?",
    "top_k": 5,
    "filters": {"folder": "HR"},
    "include_chunks": false
  }'
```

## Sample Queries & Outputs

Tested against the included `data/nimbus_sample_data/drive_upload` dataset (11 valid documents indexed into 34 chunks; 1 unsupported `.png` skipped; 4 edge-case files—encrypted, corrupt, empty, scanned PDF—reported cleanly without failing the sync):

### Sync Output
```json
{
  "status": "completed",
  "source": "local",
  "added": 11,
  "modified": 0,
  "renamed": 0,
  "deleted": 0,
  "skipped_unchanged": 0,
  "unsupported": 1,
  "failed": [
    {"file_name": "Board_Minutes_Locked.pdf", "doc_id": "Edge_Cases/Board_Minutes_Locked.pdf", "reason": "PDF is encrypted and cannot be extracted without a password"},
    {"file_name": "Corrupt_Report.pdf", "doc_id": "Edge_Cases/Corrupt_Report.pdf", "reason": "Corrupt or unreadable PDF: Stream has ended unexpectedly"},
    {"file_name": "Empty_Notes.txt", "doc_id": "Edge_Cases/Empty_Notes.txt", "reason": "Document contains no extractable text"},
    {"file_name": "Vendor_Agreement_Scanned.pdf", "doc_id": "Edge_Cases/Vendor_Agreement_Scanned.pdf", "reason": "Document contains no extractable text (possibly scanned image PDF; OCR required)"}
  ],
  "total_documents": 11,
  "total_chunks": 34,
  "duration_seconds": 0.17
}
```

### Query 1: `What is our refund policy?`
```json
{
  "answer": "Based on the indexed documents: Refund Policy (Refund_Policy.pdf) Policy code POL-REF-002. (Refund_Policy.pdf) Refund window (Refund_Policy.pdf)",
  "sources": [
    "Refund_Policy.pdf",
    "Refund_Policy_2024.pdf",
    "Travel_Expense_Policy.pdf",
    "Employee_Handbook.pdf"
  ],
  "cached": false
}
```

### Query 2: `What are our company policies on compliance?` (`filters: {"folder": "Policies"}`)
```json
{
  "answer": "Based on the indexed documents: Compliance Policy (Compliance_Policy.docx) Report suspected violations to the Compliance Officer or the anonymous ethics mailbox. (Compliance_Policy.docx) All staff complete compliance training every year by 30 June. (Compliance_Policy.docx)",
  "sources": [
    "Refund_Policy.pdf",
    "Compliance_Policy.docx"
  ],
  "cached": false
}
```

### Query 3: `How many earned leaves does an intern get?` (`filters: {"folder": "HR"}`)
```json
{
  "answer": "Based on the indexed documents: Up to 10 earned leaves may be carried forward to the next calendar year. (Leave_Policy.docx) Employment type | Earned | Casual | Sick (Leave_Policy.docx) Intern | 6 | 4 | 4 (Leave_Policy.docx)",
  "sources": [
    "Leave_Policy.docx",
    "Employee_Handbook.pdf"
  ],
  "cached": false
}
```

> Note: Outputs above were generated with the offline `local_hash` embedder and `extractive` answerer. With the default `sentence_transformers` (`all-MiniLM-L6-v2`) and an LLM API key (`OPENAI_API_KEY` or `GEMINI_API_KEY`), answers are fully synthesized natural language and semantic recall is even stronger.

## Running Tests

```bash
python -m unittest discover -s tests -v
```
