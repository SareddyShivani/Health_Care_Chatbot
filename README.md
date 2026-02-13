# HealthAssist - Healthcare Chatbot

An LLM-powered healthcare chatbot with **conversational memory** and **RAG** (Retrieval Augmented Generation), built with React and Python/FastAPI.

## Features

- **LLM Integration**: Uses OpenAI GPT-4o-mini for intelligent responses
- **RAG (Retrieval Augmented Generation)**: Answers grounded in a healthcare knowledge base
- **Conversational Memory**: Remembers conversation context for follow-up questions
- **Modern UI**: React frontend with dark theme and smooth UX

## Project Structure

```
├── backend/          # Python FastAPI backend
│   ├── main.py       # API endpoints
│   ├── rag_setup.py  # RAG pipeline & vector store
│   ├── config.py     # Configuration
│   └── knowledge_base/  # Healthcare documents for RAG
├── frontend/         # React (Vite) frontend
└── README.md
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- OpenAI API key

## Setup

### 1. Backend (Python)

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create `.env` file:

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key:
OPENAI_API_KEY=sk-your-key-here
```

### 2. Frontend (React)

```bash
cd frontend
npm install
```

## Running the Application

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/chat` | POST | Send message, get AI response |
| `/sessions/{id}/clear` | POST | Clear conversation memory |
| `/admin/rebuild-index` | POST | Rebuild RAG vector index |

## Adding Custom Knowledge

Add `.txt` files to `backend/knowledge_base/` with your healthcare content, then call:

```
POST http://localhost:8000/admin/rebuild-index
```

## Disclaimer

This chatbot provides general health information only. It is **not** a substitute for professional medical advice, diagnosis, or treatment. Always consult a qualified healthcare provider.
