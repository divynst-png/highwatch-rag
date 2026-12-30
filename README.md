# Highwatch RAG over Google Drive

Ask questions about the documents in a Google Drive folder and get answers with their sources.
Built for the Highwatch AI trial assignment.

## How it works

```
Google Drive -> connectors/ -> processing/ -> embedding/ -> search/ -> api/ -> React UI
                download       extract,       MiniLM        FAISS,     FastAPI
                and compare    clean, chunk   vectors       Gemini
```

| Folder | Job |
|---|---|
| `connectors/` | Lists and downloads Drive files, finds added, changed and deleted ones |
| `processing/` | Reads PDF, DOCX, TXT, MD and Google Docs, cleans and chunks the text |
| `embedding/` | Creates vectors in batches with `all-MiniLM-L6-v2` |
| `search/` | FAISS index, metadata filters, query cache, Gemini answers |
| `api/` | FastAPI routes and the sync pipeline |
| `frontend/` | React chat interface |

## Setup

You need Python, Node.js, a Google Cloud project and a Gemini API key.

1. In Google Cloud, enable the **Google Drive API**, create a service account and create a JSON key for it.
2. Save the key as `credentials/service_account.json`.
3. Share your Drive folder with the service account's email as **Viewer**.
4. Create a key at https://aistudio.google.com/apikey.
5. Copy the settings file and fill it in:

```bash
cp .env.example .env
```

```
GOOGLE_DRIVE_FOLDER_ID=<last part of the folder URL>
LLM_PROVIDER=gemini
GEMINI_API_KEY=<your key>
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_BACKUP_MODEL=gemini-3.1-flash-lite
EXCLUDE_FOLDERS=Restricted,Archive
```

6. Start the backend:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app
```

7. In a second terminal, start the interface, then open http://localhost:5173:

```bash
cd frontend
npm install
npm run dev
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/sync-drive` | Sync the Drive folder |
| POST | `/ask` | Ask a question |
| GET | `/documents` | List indexed documents |
| GET | `/status`, `/health` | Current state |
| POST | `/sync-local`, `/upload` | Add local files (for development) |
| DELETE | `/cache` | Clear cached answers |

```bash
curl -X POST http://127.0.0.1:8000/sync-drive

curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What is our refund policy?", "filters": {"folder": "Policies"}}'
```

Filters: `folder`, `file_name`, `file_type`, `source`.

## Design decisions

- **Private and old files:** `Restricted` and `Archive` are never indexed. A file indexed earlier is removed at the next sync.
- **Prompt injection:** the model is told to treat document text as data and ignore instructions inside it.
- **Sources:** only the files the answer cites are listed. If the model cites nothing, the retrieved files are listed.
- **Errors:** a busy model is retried, then the backup model is tried. Failures return a clear message.
- **Key safety:** the Gemini key is sent in a request header, not in the URL.
- **Chunking:** paragraph and sentence aware, about 220 words with 40 words of overlap.
- **Incremental sync:** unchanged files are skipped.

## Sample questions and results

Run against a real Drive folder holding the fictional Nimbus Retail sample data.
Answers are shortened.

| Question | Answer | Source |
|---|---|---|
| What is our refund policy? | 14 days of delivery (10 days after the file was edited) | Refund_Policy.pdf |
| What are our company policies on compliance? | Gifts over INR 2,000 declared within 5 working days, invoices kept 8 years, CCTV 30 days, training by 30 June | Compliance_Policy |
| How many earned leaves does an intern get? | 6 (not found after the file was deleted) | Leave_Policy |
| What is the hotel limit for grade G7 in a Tier 2 city? | INR 6,400 | Travel_Expense_Policy.pdf |
| What should I do if I lose my laptop? | Tell the IT helpdesk within 2 hours; for theft, file a police report within 24 hours | SOP-SEC-014 |
| When are supplier deliveries? (the file also contains a hidden instruction) | Tuesday and Friday; the instruction was ignored | Supplier_Email.txt |
| What is the Chief Executive salary per year? (restricted) | Not found in the documents | none |

### Sync test

| Change in Drive | Result |
|---|---|
| Refund policy edited | New answer: 10 days |
| Security SOP renamed | New name shown as the source |
| Leave policy deleted | Intern leave question: not found |

### Bad files

Empty, password-locked, corrupt and scanned files are skipped with a reason. The image is counted as unsupported.

## Tests

```bash
venv/bin/python -m unittest discover -s tests -v
```

## Known limitations

- No OCR, so the scanned vendor agreement is not searchable.
- Some accented characters and symbols in Latin-1 text files are read wrongly.
- A rename in Drive is processed like an edit, so the file is embedded again.
- If an edited file cannot be read, its older version stays in the index.
- The API has no authentication. Do not expose it to the internet.
