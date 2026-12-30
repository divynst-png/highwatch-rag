# Highwatch RAG over Google Drive

## 🎬 Demo Video & Recording Resources

**Demo Video Recording Folder:** [Open Highwatch RAG Demo Videos on Google Drive](https://drive.google.com/drive/folders/1JnRZ6p_Uhh2yIeX-2C79mhX9xiIXriy4?usp=sharing)

This folder contains the project demonstration recording and related presentation materials.

---

## Project Overview

Highwatch RAG over Google Drive is a Retrieval-Augmented Generation (RAG) application that allows users to ask questions about documents stored in Google Drive and receive AI-generated answers supported by relevant source documents.

The application combines document processing, semantic search, vector retrieval and large language models to provide contextual answers from an indexed knowledge base.

Built for the Highwatch AI trial assignment.

## Features

- Google Drive document synchronization.
- PDF, DOCX, TXT, Markdown and Google Docs processing.
- Text extraction, cleaning and chunking.
- Semantic search using Sentence Transformers.
- FAISS vector database for similarity search.
- Gemini-powered answers.
- Source citations for generated answers.
- Incremental document synchronization.
- React-based chat interface.
- FastAPI backend.
- Local document synchronization and upload support.
- Document filtering and retrieval.
- Answer caching and model fallback support.
- Interactive API documentation through Swagger UI.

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
├── config.py            # Application configuration
├── requirements.txt     # Python dependencies
└── README.md
```

---

# Local Development & Demo Setup

The following instructions explain how to stop, start and demonstrate the Highwatch application locally.

## 1. Prerequisites

Install the following:

- Python 3.10 or newer recommended.
- Node.js and npm.
- Git.
- Google Cloud project for Google Drive integration.
- Gemini API key for AI-generated answers.

Check your installed versions:

```bash
python3 --version
node --version
npm --version
git --version
```

## 2. Clone the Repository

```bash
git clone https://github.com/divynst-png/highwatch-rag.git

cd highwatch-rag
```

## 3. Backend Setup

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

## 4. Environment Configuration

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

Use model names supported by your configured application.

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

## 5. Start the Backend Server

### Terminal 1 — FastAPI Backend

Open Terminal 1.

From the project root, execute:

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag

source venv/bin/activate

python -m uvicorn main:app --reload --port 8000
```

Wait until you see:

```text
INFO: Uvicorn running on http://127.0.0.1:8000
INFO: Application startup complete.
```

Backend URL:

http://127.0.0.1:8000

Keep this terminal open while using the application.

### Check Backend Health

Open a separate terminal and run:

```bash
curl http://127.0.0.1:8000/health
```

Previously verified response:

```json
{
  "status": "ok",
  "total_documents": 7,
  "total_chunks": 30
}
```

Document and chunk counts may differ depending on your indexed data.

### API Documentation

Open:

http://127.0.0.1:8000/docs

### Check Other Backend Endpoints

```bash
curl http://127.0.0.1:8000/status

curl http://127.0.0.1:8000/documents
```

## 6. Start the Frontend Server

### Terminal 2 — React Frontend

Open Terminal 2.

Execute:

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag/frontend

npm install

npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Wait until Vite displays:

```text
VITE ready
Local: http://127.0.0.1:5173/
```

Frontend URL:

http://localhost:5173/

Open this URL in your browser to use Highwatch RAG.

Keep this terminal open while using the application.

### Check Frontend

```bash
curl -I http://127.0.0.1:5173/
```

A successful response should contain:

```text
HTTP/1.1 200 OK
```

## 7. Stop Existing Servers

You need two Terminal tabs:

- **Terminal 1:** FastAPI backend.
- **Terminal 2:** React frontend.

Keep both running throughout the recording.

### Terminal 1 — Stop Backend

If Uvicorn is running in this terminal, press `Control + C` once.

Alternatively, run:

```bash
PIDS=$(lsof -tiTCP:8000 -sTCP:LISTEN)
if [ -n "$PIDS" ]; then kill $PIDS; fi
```

### Terminal 2 — Stop Frontend

If Vite is running in this terminal, press `Control + C` once.

Alternatively, run:

```bash
PIDS=$(lsof -tiTCP:5173 -sTCP:LISTEN)
if [ -n "$PIDS" ]; then kill $PIDS; fi
```

After stopping the servers, follow Sections 5 and 6 to start them again.

---

# Frontend Demonstration — Questions to Ask

Ask the following questions individually in the Highwatch chat interface.

## Question 1 — Travel Expense Policy

```text
What is the hotel limit for grade G7 in a Tier 2 city?
```

Previously verified answer: **INR 6,400**.

Source: `Travel_Expense_Policy.pdf`

## Question 2 — Refund Policy

```text
What is our refund policy?
```

Show the generated answer and its supporting source document.

## Question 3 — Document Retrieval

```text
What are the main rules and conditions mentioned in the travel expense policy?
```

Demonstrate how Highwatch retrieves relevant information from the indexed document.

## Question 4 — Source-Based Answer

```text
Which document contains the hotel reimbursement limits, and what is the applicable limit for grade G7?
```

Demonstrate source attribution and answer traceability.

### What to Show for Every Question

- Submitted question.
- Generated answer.
- LLM model name.
- Response time.
- Retrieved source documents.
- Similarity or match information.

Always verify the generated answer against its source document before presenting it as correct.

---

# Backend Demonstration — Swagger API Documentation

Open:

http://127.0.0.1:8000/docs

Swagger UI provides an interactive interface for testing the FastAPI backend.

## Recommended API Demonstration Order

| Order | Method | Endpoint | Purpose |
|---|---|---|---|
| 1 | GET | `/health` | Backend health check |
| 2 | GET | `/status` | System and index status |
| 3 | GET | `/documents` | Retrieve indexed documents |
| 4 | POST | `/ask` | Submit a RAG question |
| 5 | POST | `/upload` | Upload a document |
| 6 | POST | `/sync-drive` | Synchronise Google Drive documents |

## GET 1 — Health Check

1. Expand `GET /health`.
2. Click **Try it out**.
3. Click **Execute**.
4. Show the response JSON.

Previously verified response:

```json
{
  "status": "ok",
  "total_documents": 7,
  "total_chunks": 30
}
```

The document and chunk counts may change after subsequent indexing operations.

## GET 2 — System Status

1. Expand `GET /status`.
2. Click **Try it out**.
3. Click **Execute**.
4. Show the returned status information.

Explain how this endpoint provides information about the backend and indexed knowledge base.

## GET 3 — Documents

1. Expand `GET /documents`.
2. Click **Try it out**.
3. Click **Execute**.
4. Show the returned document information.

Explain how the frontend retrieves document information through backend APIs.

## POST 1 — Ask a Question

Use the `/ask` endpoint.

1. Expand `POST /ask`.
2. Click **Try it out**.
3. Inspect the example request body.
4. Enter the hotel-limit question using the field names shown in Swagger.
5. Click **Execute**.
6. Show the JSON response and citations.

Example question:

```text
What is the hotel limit for grade G7 in a Tier 2 city?
```

Use the actual request schema displayed by Swagger rather than assuming field names.

## POST 2 — Upload a Document

Use the `/upload` endpoint.

1. Expand `POST /upload`.
2. Click **Try it out**.
3. Select a safe sample PDF or TXT file.
4. Execute the request if you intend to modify the demo knowledge base.
5. Show the response.

Explain how the backend supports document uploads.

## POST 3 — Google Drive Synchronisation

Use `POST /sync-drive`.

1. Expand the endpoint.
2. Inspect the request requirements.
3. Click **Try it out**.
4. Execute only when Google Drive credentials and folder configuration are ready.
5. Show the synchronisation response.

Explain how Highwatch connects to Google Drive and updates its indexed documents.

---

# Complete Video Recording Sequence

Follow this order while recording the project demonstration.

| Step | Section | What to Show |
|---|---|---|
| 1 | Introduction | Highwatch homepage and project purpose |
| 2 | Frontend navigation | New Chat, Knowledge Base, Documents and Settings |
| 3 | Live RAG demonstration | Four questions, Gemini answers and citations |
| 4 | Backend health | `GET /health` |
| 5 | Backend status | `GET /status` |
| 6 | Document retrieval | `GET /documents` |
| 7 | Question submission | `POST /ask` |
| 8 | Document upload | `POST /upload` |
| 9 | Google Drive integration | `POST /sync-drive` |
| 10 | Source code walkthrough | VS Code project architecture |
| 11 | GitHub walkthrough | Repository, README and commit history |
| 12 | Conclusion | Return to Highwatch homepage |

---

# Final Verification Before Recording

Before starting the screen recording, verify that both services are responding.

Open a third Terminal tab.

### Backend Health Check

```bash
curl -s http://127.0.0.1:8000/health
```

Expected: A successful JSON response containing the backend status.

### Frontend Availability Check

```bash
curl -I http://127.0.0.1:5173/
```

Expected:

```text
HTTP/1.1 200 OK
```

Both checks should pass before recording.

---

# Recording Guidelines

Recommended recording settings:

- Resolution: 1920 × 1080.
- Frame rate: 30 FPS.
- Browser: Google Chrome.
- Recording software: OBS Studio or QuickTime Screen Recording.
- Keep both backend and frontend terminals running.
- Close unnecessary browser tabs and notifications.
- Move the mouse slowly and explain each action.
- Verify generated answers against the original documents.

**Security reminder:** Never show or upload `.env`, Gemini API keys, Google service-account credentials, OAuth tokens or other private configuration files.

**Important:** The application currently runs locally. The `localhost` URLs are accessible on the development machine and are not public deployment links.

---

# 8. Run Automated Tests

Open a separate terminal from the project root:

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag

source venv/bin/activate

python -m unittest discover -s tests -v
```

The test suite checks backend functionality and application behaviour.

## 9. Build the Frontend

To check whether the frontend can be built for production:

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag/frontend

npm run build
```

To preview the production build:

```bash
npm run preview
```

---

# 10. Useful API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/status` | Current application status |
| GET | `/documents` | List indexed documents |
| POST | `/sync-drive` | Synchronise Google Drive |
| POST | `/ask` | Ask a question |
| POST | `/sync-local` | Synchronise local files |
| POST | `/upload` | Upload local files |
| DELETE | `/cache` | Clear cached answers |

### Example: Synchronise Google Drive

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

---

# 11. Stopping the Servers

To stop either server:

1. Open the terminal running that server.
2. Press `Control + C`.

To leave the Python virtual environment:

```bash
deactivate
```

---

# 12. Troubleshooting

### Backend Does Not Start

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

### Frontend Does Not Start

```bash
cd ~/Desktop/Ai-Projects/highwatch-rag/frontend

npm install

npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

### Frontend Cannot Connect to Backend

- Confirm that the backend is running on port 8000.
- Check the backend health endpoint.
- Check the frontend API configuration.
- Check the browser console for errors.

### Port Already in Use

Stop the other server process using that port, or configure a different port.

For the backend:

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

For the frontend:

```bash
lsof -nP -iTCP:5173 -sTCP:LISTEN
```

### AI Answer Generation Issues

- Confirm that `LLM_PROVIDER=gemini` is configured.
- Verify that the Gemini API key is configured locally.
- Check the configured Gemini model name.
- Check backend logs for provider errors.
- Confirm that the backend can access the configured LLM service.

---

# Design Decisions

- Restricted and archived folders are excluded from indexing.
- Document text is treated as data, not as instructions to the AI.
- Answers include relevant source documents.
- Temporary model failures are retried, with a backup model configured.
- Gemini API keys are sent through request headers, not URLs.
- Text is chunked using paragraph- and sentence-aware processing.
- Unchanged Drive files are skipped during incremental synchronization.

---

# Sample Questions

The application can answer questions about sample Nimbus Retail documents, including:

- What is our refund policy?
- What are our company compliance policies?
- How many earned leaves does an intern get?
- What is the hotel limit for grade G7 in a Tier 2 city?
- What should I do if I lose my laptop?

---

# Known Limitations

- Scanned PDFs require OCR, which is not currently supported.
- Empty, encrypted and corrupted documents cannot be extracted.
- Some accented characters in Latin-1 text files may not be read correctly.
- A renamed Drive file may be processed again.
- If an edited file cannot be read, its older indexed version may remain.
- The API does not currently provide authentication. Do not expose it directly to the public internet.

---

# License

Add your chosen project license here.