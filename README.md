# Network Knowledge Base

A local-first knowledge management system for Network Engineers.

## Quick Start

```bash
# Development
cd backend && python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python main.py

# Frontend
cd frontend && npm install && npm run dev
```

## Project Structure

```
network-kb/
├── backend/          # FastAPI server
├── frontend/         # React web app
├── kb/               # Markdown knowledge base
│   ├── cisco/
│   ├── juniper/
│   └── troubleshooting/
└── docs/             # Project documentation
```

## Features

- 🔍 Hybrid search (fuzzy + semantic)
- 🤖 LLM-powered Q&A with Gemini
- 📝 Markdown-based knowledge storage
- 🔗 Backlinks support
- 📊 Knowledge gap tracking
- ✅ Admin approval workflow

## Tech Stack

- **Backend**: Python FastAPI, SQLite, ChromaDB
- **Frontend**: React, Vite, Tailwind CSS
- **LLM**: Gemini API
- **Version Control**: Git
