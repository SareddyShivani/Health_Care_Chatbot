"""RAG (Retrieval Augmented Generation) setup for healthcare chatbot."""
import os
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import Chroma
from langchain_community.document_loaders import TextLoader
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from config import get_settings


def load_knowledge_base():
    """Load healthcare documents from knowledge base directory."""
    kb_path = Path(__file__).parent / "knowledge_base"
    documents = []
    
    for file_path in kb_path.glob("*.txt"):
        try:
            loader = TextLoader(str(file_path), encoding="utf-8")
            docs = loader.load()
            documents.extend(docs)
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
    
    return documents


def create_vector_store(persist_directory: str = None):
    """Create ChromaDB vector store from healthcare documents."""
    settings = get_settings()
    persist_dir = persist_directory or settings.chroma_persist_directory
    
    documents = load_knowledge_base()
    if not documents:
        raise ValueError("No documents found in knowledge_base folder")
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        length_function=len,
    )
    splits = text_splitter.split_documents(documents)
    
    embeddings = OpenAIEmbeddings(openai_api_key=settings.openai_api_key)
    vectorstore = Chroma.from_documents(
        documents=splits,
        embedding=embeddings,
        persist_directory=persist_dir,
    )
    
    return vectorstore


def get_or_create_vector_store():
    """Get existing vector store or create new one."""
    settings = get_settings()
    persist_dir = settings.chroma_persist_directory
    
    if os.path.exists(persist_dir) and os.listdir(persist_dir):
        embeddings = OpenAIEmbeddings(openai_api_key=settings.openai_api_key)
        return Chroma(
            persist_directory=persist_dir,
            embedding_function=embeddings,
        )
    
    return create_vector_store()


def create_healthcare_chain(vectorstore):
    """Create RAG chain with healthcare-specific prompt."""
    settings = get_settings()
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.3,
        openai_api_key=settings.openai_api_key,
    )
    
    system_prompt = """You are a helpful healthcare assistant. Your role is to provide general health information and guidance based on the provided context.

Important guidelines:
- Use ONLY the retrieved context to answer questions. If the context doesn't contain relevant information, say so clearly.
- Always include a disclaimer that you are not a substitute for professional medical advice.
- For emergencies (chest pain, difficulty breathing, severe injury), recommend seeking immediate medical care.
- Be empathetic, clear, and avoid medical jargon when possible.
- Never diagnose conditions or prescribe treatments - encourage users to consult healthcare professionals.

Context from knowledge base:
{context}
"""
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
    ])
    
    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
    
    document_chain = create_stuff_documents_chain(llm, prompt)
    rag_chain = create_retrieval_chain(retriever, document_chain)
    
    return rag_chain


def format_chat_history(messages):
    """Format chat history for the chain."""
    formatted = []
    for msg in messages:
        if msg.get("role") == "user":
            formatted.append(HumanMessage(content=msg.get("content", "")))
        elif msg.get("role") == "assistant":
            formatted.append(AIMessage(content=msg.get("content", "")))
    return formatted
