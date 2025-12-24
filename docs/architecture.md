# NetEng KB - Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend                              │
│                   React + Vite + Tailwind                    │
│                    http://localhost:5173                     │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP/JSON
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                        Backend                               │
│                      FastAPI Server                          │
│                    http://localhost:8000                     │
├──────────────┬──────────────┬───────────────────────────────┤
│   Indexer    │   Search     │         RAG Pipeline          │
│  (Markdown)  │ (BM25+FTS5)  │    (ChromaDB + Gemini)        │
└──────┬───────┴──────┬───────┴───────────────────────────────┘
       │              │
       ▼              ▼
┌──────────────┐ ┌────────────────────────────────────────────┐
│  kb/*.md     │ │              SQLite + FTS5                 │
│  (Git repo)  │ │    entries, flagged_questions, chat        │
└──────────────┘ └────────────────────────────────────────────┘
```

## Key Components

### Database (SQLite + FTS5)
- **entries**: Indexed markdown content
- **entries_fts**: Full-text search virtual table
- **flagged_questions**: Unanswered queries for review (gap tracking)
- **chat_sessions/messages**: Conversation history

### Search Pipeline
1. User query → Hybrid Search (BM25 + Vector)
2. **Web Fallback**: Google Custom Search API if KB empty
3. **LLM Synthesis**: Gemini API generates answer from KB or Web results

### Knowledge Flow
1. Markdown files in `kb/` directory (or Admin Dashboard input)
2. Indexer parses frontmatter + content
3. Stored in SQLite with checksum
4. FTS5 triggers keep search index synced

### Deployment (Docker)
- **Frontend**: Nginx serving React static build (port 80)
- **Backend**: Python FastAPI container (port 8001)
- **Orchestration**: Docker Compose with restart policies

## Tech Stack

| Layer | Choice | Rationale |
|-------|--------|-----------|
| Frontend | React + Vite | Fast dev, simple |
| Backend | FastAPI | Async, auto docs |
| Database | SQLite + FTS5 | Embedded, fast |
| Vector DB | ChromaDB | Local-first |
| LLM | Gemini API | Free tier |
