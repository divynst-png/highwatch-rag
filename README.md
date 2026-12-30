# Highwatch RAG over Google Drive

Ask questions about documents in a Google Drive folder and receive AI-generated answers with their sources.

Built for the Highwatch AI trial assignment.

## Features

- Google Drive document synchronization
- PDF, DOCX, TXT, Markdown and Google Docs processing
- Text extraction, cleaning and chunking
- Semantic search using Sentence Transformers
- FAISS vector database
- Gemini-powered answers
- Source citations for answers
- Incremental document synchronization
- React-based chat interface
- FastAPI backend
- Local document syncing and upload support

## Project Structure

```text
highwatch-rag/
├── api/                 # FastAPI routes and services
├── connectors/          # Google Drive integration
├── processing/          # Document extraction and chunking
├── embedding/           # Text embeddings
├── search/              # FAISS search and answer generation
├── frontend/            # React + Vite frontend
├── tests/               # Automated tests
├── data/                # Sample/local data
├── main.py              # Backend entry point
├── requirements.txt     # Python dependencies
└── README.md
```

## Prerequisites

Install the following:

- Python 3.10 or newer recommended
- Node.js and npm
- Git
- Google Cloud project (for Google Drive integration)
- Gemini API key (for AI-generated answers)

Check your installed versions:

```bash
python3 --version
node --version
npm --version
git --version
```

## 1. Clone the Repository

```bash
git clone https://github.com/divynst-png/highwatch-rag.git

cd highwatch-rag
```

## 2. Backend Setup

Create a Python virtual environment:

```bash
python3 -m venv venv
```

Activate it:

**macOS / Linux:**

```bash
source venv/bin/activate
```

**Windows:**

```bash
venv\Scripts\activate
```

Install backend dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 3. Environment Configuration

Create your local environment file:

```bash
cp .env.example .env
```

Open `.env` and configure the required values:

```env
GOOGLE_DRIVE_FOLDER_ID=your_google_drive_folder_id
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_configured_gemini_model
GEMINI_BACKUP_MODEL=your_backup_gemini_model
EXCLUDE_FOLDERS=Restricted,Archive
```

Use the model names supported by your configured application.

### Google Drive Setup

1. Open Google Cloud Console.
2. Enable the Google Drive API.
3. Create a service account and download its JSON key.
4. Save the key as `credentials/service_account.json`.
5. Share the Google Drive folder with the service account email.
6. Give the service account Viewer access.
7. Add your Google Drive folder ID to `.env`.

Get a Gemini API key:

https://aistudio.google.com/apikey

**Important:** Never upload `.env`, service account JSON files, API keys or credentials to GitHub.

## 4. Start the Backend Server

Open Terminal 1.

From the project root:

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag
source venv/bin/activate
python -m uvicorn main:app --reload --port 8000
```

The backend should run at:

http://127.0.0.1:8000

Keep this terminal open while using the application.

### Check Backend Health

Open a second terminal and run:

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "total_documents": 7,
  "total_chunks": 30
}
```

Document and chunk counts may differ depending on your data.

### API Documentation

Open:

http://127.0.0.1:8000/docs

### Check Other Backend Endpoints

```bash
curl http://127.0.0.1:8000/status

curl http://127.0.0.1:8000/documents
```

## 5. Start the Frontend Server

Open Terminal 2.

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag/frontend
npm install
npm run dev
```

The frontend should run at:

http://localhost:5173

Open that URL in your browser to use Highwatch RAG.

Keep this terminal open while using the application.

### Check Frontend

```bash
curl -I http://localhost:5173
```

A successful response should contain:

```text
HTTP/1.1 200 OK
```

## 6. Run Automated Tests

Open a separate terminal from the project root:

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag

source venv/bin/activate

python -m unittest discover -s tests -v
```

The test suite checks the backend functionality and application behavior.

## 7. Build the Frontend

To check whether the frontend can be built for production:

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag/frontend

npm run build
```

To preview the production build:

```bash
npm run preview
```

## 8. Useful API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/status` | Current application status |
| GET | `/documents` | List indexed documents |
| POST | `/sync-drive` | Synchronize Google Drive |
| POST | `/ask` | Ask a question |
| POST | `/sync-local` | Synchronize local files |
| POST | `/upload` | Upload local files |
| DELETE | `/cache` | Clear cached answers |

### Example: Synchronize Google Drive

```bash
curl -X POST http://127.0.0.1:8000/sync-drive
```

### Example: Ask a Question

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What is our refund policy?", "filters": {"folder": "Policies"}}'
```

Available filters include:

- `folder`
- `file_name`
- `file_type`
- `source`

## 9. Stopping the Servers

To stop either server:

1. Open the terminal running that server.
2. Press `CTRL + C`.

To leave the Python virtual environment:

```bash
deactivate
```

## 10. Troubleshooting

### Backend does not start

Make sure you are in the project root and the virtual environment is activated.

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag
source venv/bin/activate
python -m uvicorn main:app --reload --port 8000
```

If dependencies are missing:

```bash
python -m pip install -r requirements.txt
```

### Frontend does not start

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag/frontend
npm install
npm run dev
```

### Frontend cannot connect to backend

- Confirm that the backend is running on port 8000.
- Check the backend health endpoint.
- Check the frontend API configuration.
- Check the browser console for errors.

### Port already in use

Stop the other server process using that port, or configure a different port.

## Design Decisions

- Restricted and archived folders are excluded from indexing.
- Document text is treated as data, not as instructions to the AI.
- Answers include relevant source documents.
- Temporary model failures are retried, with a backup model configured.
- Gemini API keys are sent through request headers, not URLs.
- Text is chunked using paragraph- and sentence-aware processing.
- Unchanged Drive files are skipped during incremental synchronization.

## Sample Questions

The application can answer questions about sample Nimbus Retail documents, including:

- What is our refund policy?
- What are our company compliance policies?
- How many earned leaves does an intern get?
- What is the hotel limit for grade G7 in a Tier 2 city?
- What should I do if I lose my laptop?

## Known Limitations

- Scanned PDFs require OCR, which is not currently supported.
- Empty, encrypted and corrupted documents cannot be extracted.
- Some accented characters in Latin-1 text files may not be read correctly.
- A renamed Drive file may be processed again.
- If an edited file cannot be read, its older indexed version may remain.
- The API does not currently provide authentication. Do not expose it directly to the public internet.

## License

Add your chosen project license here.
