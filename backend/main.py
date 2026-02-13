"""Healthcare Chatbot API - FastAPI backend with LLM, RAG, and conversational memory."""
from contextlib import asynccontextmanager
from typing import List, Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import get_settings
from rag_setup import (
    get_or_create_vector_store,
    create_healthcare_chain,
    format_chat_history,
    create_vector_store,
)

# In-memory session storage (use Redis/DB in production)
session_memory: dict[str, list] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize vector store and RAG chain on startup."""
    try:
        settings = get_settings()
        if not settings.openai_api_key:
            print("WARNING: OPENAI_API_KEY not set. Add it to .env for full functionality.")
            app.state.rag_chain = None
            app.state.vectorstore = None
        else:
            app.state.vectorstore = get_or_create_vector_store()
            app.state.rag_chain = create_healthcare_chain(app.state.vectorstore)
        yield
    except Exception as e:
        print(f"Startup error: {e}")
        app.state.rag_chain = None
        app.state.vectorstore = None
        yield


app = FastAPI(
    title="Healthcare Chatbot API",
    description="LLM-powered healthcare assistant with RAG and conversational memory",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    sources: Optional[List[dict]] = None


@app.get("/")
def root():
    return {"status": "ok", "message": "Healthcare Chatbot API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


def get_or_create_session(session_id: Optional[str]) -> str:
    """Get existing session or create new one."""
    if session_id and session_id in session_memory:
        return session_id
    new_id = str(uuid4())
    session_memory[new_id] = []
    return new_id


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """Process chat message with RAG and conversational memory."""
    if not hasattr(app.state, "rag_chain") or app.state.rag_chain is None:
        raise HTTPException(
            status_code=503,
            detail="Chat service unavailable. Set OPENAI_API_KEY in .env and restart.",
        )
    
    session_id = get_or_create_session(request.session_id)
    history = session_memory[session_id]
    
    # Format conversation history (keep last 10 exchanges for context)
    chat_history = format_chat_history(history[-20:]) if history else []
    
    try:
        result = app.state.rag_chain.invoke({
            "input": request.message,
            "chat_history": chat_history,
        })
        
        response_text = result.get("answer", "I'm sorry, I couldn't generate a response.")
        if not isinstance(response_text, str):
            response_text = str(response_text) if response_text else "I'm sorry, I couldn't generate a response."
        
        raw_context = result.get("context", [])
        sources = None
        if raw_context:
            try:
                sources = []
                for doc in raw_context:
                    content = getattr(doc, "page_content", str(doc))[:200] + "..."
                    sources.append({"content": content})
            except Exception:
                pass
        
        # Store in conversational memory
        session_memory[session_id].append({"role": "user", "content": request.message})
        session_memory[session_id].append({"role": "assistant", "content": response_text})
        
        return ChatResponse(
            response=response_text,
            session_id=session_id,
            sources=sources,
        )
    
    except Exception as e:
        import traceback
        err_msg = str(e)
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=err_msg)


@app.post("/sessions/{session_id}/clear")
def clear_session(session_id: str):
    """Clear conversational memory for a session."""
    if session_id in session_memory:
        session_memory[session_id] = []
    return {"status": "cleared", "session_id": session_id}


@app.post("/admin/rebuild-index")
def rebuild_index():
    """Rebuild the vector store from knowledge base (admin endpoint)."""
    try:
        settings = get_settings()
        if not settings.openai_api_key:
            raise HTTPException(500, "OPENAI_API_KEY required")
        
        create_vector_store()
        app.state.vectorstore = get_or_create_vector_store()
        app.state.rag_chain = create_healthcare_chain(app.state.vectorstore)
        return {"status": "index rebuilt successfully"}
    except Exception as e:
        raise HTTPException(500, str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
