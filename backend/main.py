"""
NetEng KB - FastAPI Main Server
"""
import os
import logging
from contextlib import asynccontextmanager
from typing import Optional
from uuid import uuid4

# Load .env BEFORE importing modules that read env vars
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from database import db
from indexer import KBIndexer
from semantic_search import vector_store, HybridSearch
from llm import RAGPipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Request/Response models
class SearchRequest(BaseModel):
    query: str
    limit: int = 10


class SearchResult(BaseModel):
    id: Optional[int] = None
    file_path: str
    title: str
    vendor: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[str] = None
    snippet: Optional[str] = None
    score: Optional[float] = None
    rrf_score: Optional[float] = None
    semantic_score: Optional[float] = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    total: int
    mode: str = "fuzzy"  # fuzzy, semantic, hybrid


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    response: str
    sources: list[str]
    flagged: bool = False
    model_used: Optional[str] = None
    web_search_available: bool = False  # Hint that web search can be triggered


class WebSearchRequest(BaseModel):
    question: str
    flagged_id: Optional[int] = None  # Link to existing flagged question


class WebSearchResponse(BaseModel):
    question: str
    answer: str
    sources: list[str]
    model: str
    flagged_id: Optional[int] = None


class FlaggedQuestionResponse(BaseModel):
    id: int
    question: str
    asked_count: int
    first_asked_at: str
    last_asked_at: str
    status: str
    web_search_result: Optional[str] = None


class ApprovalRequest(BaseModel):
    flagged_id: int
    action: str  # approve, reject
    notes: Optional[str] = None


class IndexResponse(BaseModel):
    indexed: int
    skipped: int
    errors: int
    vectors: int = 0


class HealthResponse(BaseModel):
    status: str
    version: str


# Lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("Starting NetEng KB server...")
    await db.init_schema()
    
    # Initial indexing if needed
    kb_path = os.getenv("KB_PATH", "../kb")
    try:
        indexer = KBIndexer(kb_path)
        stats = await indexer.index_all()
        logger.info(f"Initial indexing: {stats}")
    except Exception as e:
        logger.warning(f"Initial indexing skipped: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await db.close()


# App
app = FastAPI(
    title="NetEng KB",
    description="Knowledge Base for Network Engineers",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Routes
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(status="ok", version="1.0.0")


@app.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(10, ge=1, le=50, description="Max results"),
    mode: str = Query("hybrid", description="Search mode: fuzzy, semantic, hybrid"),
):
    """
    Search over knowledge base
    
    Modes:
    - fuzzy: FTS5 BM25 ranking (fast, exact match)
    - semantic: Vector similarity (contextual understanding)
    - hybrid: Combined BM25 + semantic with RRF fusion (recommended)
    """
    try:
        if mode == "fuzzy":
            results = await db.fuzzy_search(q, limit)
        elif mode == "semantic":
            results = vector_store.search(q, top_k=limit)
        else:  # hybrid (default)
            hybrid = HybridSearch(db, vector_store, alpha=0.5)
            results = await hybrid.search(q, top_k=limit)
        
        return SearchResponse(
            query=q,
            results=[SearchResult(**r) for r in results],
            total=len(results),
            mode=mode,
        )
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/entry/{file_path:path}")
async def get_entry(file_path: str):
    """Get full entry by file path"""
    entry = await db.get_entry_by_path(file_path)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    return entry


@app.post("/reindex", response_model=IndexResponse)
async def reindex(rebuild_vectors: bool = True):
    """
    Reindex all markdown files in KB
    
    Args:
        rebuild_vectors: If True, clear and rebuild vector embeddings
    """
    kb_path = os.getenv("KB_PATH", "../kb")
    try:
        indexer = KBIndexer(kb_path)
        stats = await indexer.index_all(rebuild_vectors=rebuild_vectors)
        return IndexResponse(**stats)
    except Exception as e:
        logger.error(f"Reindex error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat with the knowledge base using RAG + LLM
    
    Flow:
    1. Retrieve relevant KB chunks via hybrid search
    2. Build context from retrieved documents
    3. Generate synthesized response using Gemini
    4. Fall back to search results if LLM unavailable
    """
    session_id = request.session_id or str(uuid4())
    
    # Create RAG pipeline with hybrid search
    hybrid = HybridSearch(db, vector_store, alpha=0.5)
    rag = RAGPipeline(hybrid)
    
    try:
        # Generate RAG response
        result = await rag.generate(request.message, top_k=5)
        
        # Check if no results found
        if not result["sources"]:
            # Flag the question as unanswered
            await db.flag_question(request.message)
            return ChatResponse(
                session_id=session_id,
                response="I couldn't find relevant information in the knowledge base for your query. This question has been flagged for review. Would you like me to search the web for an answer?",
                sources=[],
                flagged=True,
                model_used=None,
            )
        
        return ChatResponse(
            session_id=session_id,
            response=result["response"],
            sources=result["sources"],
            flagged=False,
            model_used=result.get("model_used"),
        )
    except Exception as e:
        logger.error(f"Chat error: {e}")
        # Fallback to simple search
        results = await hybrid.search(request.message, top_k=3)
        sources = [r["file_path"] for r in results]
        
        return ChatResponse(
            session_id=session_id,
            response=f"*Error generating response: {e}*\n\nHere are relevant KB entries:\n" + "\n".join([f"- {r['title']}" for r in results]),
            sources=sources,
            flagged=False,
            model_used=None,
        )


@app.get("/flagged")
async def get_flagged_questions(status: str = "pending"):
    """Get flagged/unanswered questions"""
    questions = await db.get_flagged_questions(status)
    return {"questions": questions, "total": len(questions)}


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Streaming chat using Server-Sent Events (SSE)
    
    Returns chunks of the response as they are generated
    """
    hybrid = HybridSearch(db, vector_store, alpha=0.5)
    rag = RAGPipeline(hybrid)
    
    async def generate_chunks():
        try:
            async for chunk in rag.generate_stream(request.message, top_k=5):
                # SSE format: data: <content>\n\n
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield f"data: [ERROR] {e}\n\n"
    
    return StreamingResponse(
        generate_chunks(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============================================================
# Web Search Fallback Endpoints
# ============================================================

@app.post("/web-search", response_model=WebSearchResponse)
async def web_search(request: WebSearchRequest):
    """
    Search the web using Perplexity API
    Used when KB doesn't have an answer
    """
    from web_search import perplexity
    
    if not perplexity.is_available():
        raise HTTPException(
            status_code=503,
            detail="Web search not available. Configure PERPLEXITY_API_KEY."
        )
    
    result = await perplexity.search(request.question)
    
    if not result:
        raise HTTPException(status_code=500, detail="Web search failed")
    
    # Store result in flagged question if linked
    flagged_id = request.flagged_id
    if flagged_id:
        await db.update_flagged_web_result(flagged_id, result)
    
    return WebSearchResponse(
        question=request.question,
        answer=result["answer"],
        sources=result.get("sources", []),
        model=result.get("model", "perplexity"),
        flagged_id=flagged_id,
    )


@app.get("/web-search/status")
async def web_search_status():
    """Check if web search is available"""
    from web_search import perplexity
    return {"available": perplexity.is_available()}


# ============================================================
# Gap Tracking / Flagged Questions Endpoints
# ============================================================

@app.get("/flagged")
async def get_flagged_questions(
    status: str = Query("pending", regex="^(pending|approved|rejected)$"),
    limit: int = Query(50, ge=1, le=200),
):
    """Get flagged questions by status"""
    questions = await db.get_flagged_questions(status)
    return {
        "questions": questions[:limit],
        "total": len(questions),
        "status": status,
    }


@app.get("/flagged/{flagged_id}")
async def get_flagged_question(flagged_id: int):
    """Get single flagged question by ID"""
    question = await db.get_flagged_by_id(flagged_id)
    if not question:
        raise HTTPException(status_code=404, detail="Flagged question not found")
    return question


@app.post("/flagged/{flagged_id}/approve")
async def approve_flagged(flagged_id: int, request: ApprovalRequest):
    """
    Approve or reject a flagged question
    """
    if request.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")
    
    question = await db.get_flagged_by_id(flagged_id)
    if not question:
        raise HTTPException(status_code=404, detail="Flagged question not found")
    
    await db.update_flagged_status(
        flagged_id=flagged_id,
        status="approved" if request.action == "approve" else "rejected",
        reviewed_by="admin",  # TODO: get from auth
        notes=request.notes,
    )
    
    return {"status": "ok", "action": request.action, "flagged_id": flagged_id}


@app.get("/admin/stats")
async def admin_stats():
    """Get KB health and gap tracking stats"""
    conn = await db.connect()
    
    # Entry counts
    entries_cursor = await conn.execute(
        "SELECT COUNT(*) as total, vendor, category FROM entries GROUP BY vendor, category"
    )
    entries_by_category = [dict(r) for r in await entries_cursor.fetchall()]
    
    # Total entries
    total_cursor = await conn.execute("SELECT COUNT(*) as count FROM entries")
    total_entries = (await total_cursor.fetchone())["count"]
    
    # Flagged counts
    flagged_cursor = await conn.execute("""
        SELECT status, COUNT(*) as count 
        FROM flagged_questions 
        GROUP BY status
    """)
    flagged_stats = {r["status"]: r["count"] for r in await flagged_cursor.fetchall()}
    
    # Stale entries (>6 months since verified)
    stale_cursor = await conn.execute("""
        SELECT COUNT(*) as count FROM entries 
        WHERE last_verified < date('now', '-6 months')
        OR last_verified IS NULL
    """)
    stale_entries = (await stale_cursor.fetchone())["count"]
    
    return {
        "entries": {
            "total": total_entries,
            "by_category": entries_by_category,
            "stale": stale_entries,
        },
        "flagged": flagged_stats,
        "web_search_available": True,  # TODO: check perplexity
    }


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=debug,
    )
