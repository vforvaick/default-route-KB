# NetEng KB - Setup Guide

## Prerequisites

- Python 3.10+
- Node.js 18+
- Git

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# Run server
python main.py
```

Backend will start at `http://localhost:8000`

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

Frontend will start at `http://localhost:5173`

### 3. Access the App

Open `http://localhost:5173` in your browser.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/search?q=query` | GET | Fuzzy search |
| `/chat` | POST | Chat with KB |
| `/reindex` | POST | Reindex markdown files |
| `/flagged` | GET | Get flagged questions |

## Project Structure

```
network-kb/
├── backend/
│   ├── main.py         # FastAPI server
│   ├── database.py     # SQLite + FTS5
│   └── indexer.py      # Markdown indexer
├── frontend/
│   └── src/
│       ├── App.jsx     # Main chat UI
│       └── components/
├── kb/                 # Markdown knowledge base
│   ├── cisco/
│   ├── juniper/
│   └── troubleshooting/
└── docs/
```

## Adding Knowledge

1. Create markdown file in `kb/` directory
2. Add frontmatter metadata
3. Restart backend or call `/reindex`

Example:
```markdown
---
title: Your Title
vendor: cisco
category: routing
tags: [tag1, tag2]
---

# Content here
```
