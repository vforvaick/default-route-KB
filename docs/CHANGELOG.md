# Changelog

All notable changes to NetEng KB will be documented here.

## [2026-01-26] - F5 & Infoblox Knowledge Base

### Added
- **F5 BIG-IP Knowledge:**
  - `bigip-commands.md` - TMSH, virtual servers, pools, monitors, SSL, HA
  - `bigip-troubleshooting.md` - Diagnostics, debugging, performance
  - `bigip-irules.md` - TCL scripting, traffic manipulation
- **F5 BIG-IQ Knowledge:**
  - `bigiq-management.md` - Device discovery, licensing, AS3/DO
- **Infoblox Knowledge:**
  - `dns-commands.md` - WAPI, zones, records, IPAM
  - `dhcp-management.md` - Networks, ranges, leases, failover
  - `troubleshooting.md` - DNS/DHCP/Grid diagnostics

### Files Added
- `kb/f5/bigip-commands.md`
- `kb/f5/bigip-troubleshooting.md`
- `kb/f5/bigip-irules.md`
- `kb/f5/bigiq-management.md`
- `kb/infoblox/dns-commands.md`
- `kb/infoblox/dhcp-management.md`
- `kb/infoblox/troubleshooting.md`

### CLIProxy Integration
- **LLM Provider:** Switched from Google Generative AI to CLIProxy (OpenAI compatible)
- **Model:** `gemini-2.5-flash`
- **Gateway:** Connected to `fight-dos` (161.118.210.22:8317)
- **Files Modified:** `backend/llm.py`, `backend/requirements.txt`, `backend/.env`

### Fixed
- **RAG Context Truncation:** Increased LLM context window to 10k chars to support long documents (previously 1500 chars).
- **Semantic Search:** Hydrated semantic-only search results with full DB content to prevent empty snippets.

---

## [2024-12-24] - Admin Dashboard + Docker (Week 11-12)

### Added
- **Admin Dashboard** (`frontend/src/components/AdminDashboard.jsx`)
  - KB health overview: total entries, stale entries, pending questions
  - Entries by category breakdown
  - Flagged questions management with web search integration
  - Approve/reject workflow for flagged items
- **Docker Deployment Files:**
  - `backend/Dockerfile` - Python 3.11 slim
  - `frontend/Dockerfile` - Multi-stage Node 20 + nginx
  - `frontend/nginx.conf` - API proxy with SSE support
  - `docker-compose.yml` - Full stack orchestration
  - `.dockerignore` - Exclude dev files

### Changed
- Added ⚙️ admin button to header in `App.jsx`

### Deployment
```bash
# Build and run with Docker
docker-compose up --build

# Access
# Frontend: http://localhost:80
# Backend:  http://localhost:8001

# VPS Deployment (fight-cuatro)
# Public URL: http://43.134.1.135
```

---

## [2024-12-23] - Gap Tracking & Web Search (Week 9-10)

### Added
- `backend/web_search.py` - Perplexity API integration for web search fallback
  - Trusted domains whitelist (cisco.com, juniper.net, networklessons.com, etc.)
  - Domain-filtered search for reliable results
- **New API Endpoints:**
  - `POST /web-search` - Search the web when KB doesn't have answer
  - `GET /web-search/status` - Check if Perplexity API is configured
  - `GET /flagged` - List flagged questions by status
  - `GET /flagged/{id}` - Get single flagged question
  - `POST /flagged/{id}/approve` - Approve/reject flagged questions
  - `GET /admin/stats` - KB health metrics and gap tracking stats
- **Database methods:**
  - `get_flagged_by_id`, `update_flagged_web_result`, `update_flagged_status`, `get_top_flagged`

### API Examples
```bash
# Check web search availability
GET /web-search/status → {"available": true/false}

# Get pending flagged questions  
GET /flagged → {questions: [...], total: 1}

# Admin dashboard stats
GET /admin/stats → {entries: {total: 3, stale: 3}, flagged: {pending: 1}}
```

---

## [2024-12-23] - Model-First Rotation & LLM Working

---

## [2024-12-23] - RAG + LLM Implementation (Week 5-6)

### Added
- `backend/llm.py` - Gemini API integration with RAG pipeline
  - `RAGPipeline` class for retrieve-then-generate workflow
  - Context building from search results
  - Streaming response support
  - Graceful fallback when API key not configured
- SSE streaming endpoint (`/chat/stream`)
- LLM synthesis in chat endpoint

### Changed
- `backend/main.py` - Chat endpoint now uses RAGPipeline
- ChatResponse model includes `model_used` field

---

## [2024-12-23] - Semantic Search Implementation (Week 3-4)

### Added
- `backend/semantic_search.py` - Vector store and hybrid search module
  - VectorStore class using numpy for cosine similarity
  - HybridSearch class with Reciprocal Rank Fusion (RRF)
- Hybrid search API endpoint (`/search?mode=hybrid`)
- Vector reindexing capability (`/reindex?rebuild_vectors=true`)

### Technical Details
- Embedding model: `all-MiniLM-L6-v2` (sentence-transformers)
- RRF constant: k=60, alpha=0.5 (balanced BM25/semantic)

---

## [2024-12-14] - Initial Foundation (Week 1-2)

### Added
- Project structure with backend, frontend, kb, docs directories
- FastAPI backend with SQLite + FTS5 for hybrid search
- React frontend with chat interface and search modal
- Sample KB entries (OSPF commands, troubleshooting, connectivity-101)
- Markdown indexer with frontmatter parsing
- Knowledge gap tracking (flagged questions)

### Reference
- Session: 5d5ce789-b567-42b8-8551-d07a083194ee
