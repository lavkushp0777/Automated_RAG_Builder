# Universal Multi-Modal RAG Builder

A production-ready, scalable SaaS platform for building intelligent Retrieval-Augmented Generation (RAG) systems from heterogeneous data sources. Supports PDFs, Word, Excel, images, audio, video, web URLs, APIs, and live databases with Bring Your Own Infrastructure (BYOI) capabilities.

## Features

- **Multi-Modal Data Ingestion**: PDF, DOCX, Excel/CSV, images (OCR), audio/video (Whisper), web URLs, APIs, MySQL, PostgreSQL, MongoDB
- **BYOI (Bring Your Own Infrastructure)**: Connect AWS S3, GCS, Azure Blob, Pinecone, Weaviate, Milvus, Chroma, FAISS, PostgreSQL, MySQL, MongoDB
- **Flexible Embeddings**: OpenAI, HuggingFace, Instructor, local models
- **Multi-LLM Support**: OpenAI GPT, Google Gemini, Anthropic Claude, HuggingFace, Ollama
- **Advanced Retrieval**: Top-k, MMR, hybrid search, query expansion, re-ranking
- **Modern UI**: Next.js 14, TypeScript, Tailwind CSS, real-time WebSockets, ChatGPT-like interface

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Next.js Frontend                              │
│  (Chat UI | Datasets | Integrations | Analytics | Workspaces)     │
└──────────────────────────────┬──────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│                     FastAPI Backend                               │
│  ┌─────────┐ ┌──────────┐ ┌─────────────┐ ┌──────────────────┐   │
│  │Auth/RBAC│ │ Ingestion │ │ Retrieval   │ │ LLM Orchestration│   │
│  └─────────┘ └──────────┘ └─────────────┘ └──────────────────┘   │
│  ┌─────────┐ ┌──────────┐ ┌─────────────┐ ┌──────────────────┐   │
│  │Embedding│ │ Vector DB │ │ Query Engine│ │ Storage Abstraction│  │
│  └─────────┘ └──────────┘ └─────────────┘ └──────────────────┘   │
└──────────────────────────────┬──────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│  Redis │ PostgreSQL │ S3/GCS/Azure │ Pinecone/Weaviate/Chroma    │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Docker & Docker Compose (recommended), or
- Node.js 20+, Python 3.11+, PostgreSQL 16, Redis 7

### Option 1: Docker (Recommended)

```bash
# Copy environment
cp .env.example .env
# Edit .env and add OPENAI_API_KEY for embeddings/LLM

# Start all services
docker-compose up -d

# Access:
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/api/docs
```

### Option 1b: Production Docker (with reverse proxy)

```bash
cp .env.example .env
# set DB/Redis/keys/JWT_SECRET and NEXT_PUBLIC_API_URL=https://api.yourdomain.com/api/v1
docker-compose -f docker-compose.prod.yml up -d --build
```

Use `nginx.conf` as a reverse proxy template (frontend at `/`, backend at `/api/`).

### Option 1c: Free-tier hosting (Render + Vercel)

- Backend: Deploy to Render with `render.yaml` (envs: DATABASE_URL, DATABASE_SYNC_URL, REDIS_URL, OPENAI_API_KEY, JWT_SECRET, ENVIRONMENT=production, DEBUG=false, VECTOR_DB_PROVIDER=chroma).  
- Frontend: Deploy to Vercel; set `NEXT_PUBLIC_API_URL=https://<render-backend>.onrender.com/api/v1` (see `frontend/.env.production.local.example`).  
- Database: Neon free-tier Postgres; Redis: Upstash free-tier; keep Chroma inside the backend container (ephemeral, fine for demos) or switch to a managed vector DB later.

### Option 2: Local Development

```bash
# 1. Start PostgreSQL and Redis (or use Docker for just these)
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:16-alpine
docker run -d -p 6379:6379 redis:7-alpine

# 2. Backend
cd backend
pip install -r requirements.txt  # or requirements-minimal.txt for lighter install
cp ../.env.example .env
# Add OPENAI_API_KEY to .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 3. Frontend (new terminal)
cd frontend
npm install
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local
npm run dev
```

Then open http://localhost:3000, register, create a workspace, create a dataset, upload documents (or add URLs), and chat!

## Key Features

- **Multi-Modal Ingestion**: PDF, DOCX, Excel, CSV, TXT, images (OCR), audio/video (Whisper), web URLs
- **Real-Time Status**: WebSocket updates during document processing
- **BYOI**: Connect your own S3, GCS, Pinecone, Weaviate, etc. via Integrations
- **Streaming Chat**: ChatGPT-like interface with source attribution

### Environment Variables

Copy `.env.example` to `.env` and configure:

- `DATABASE_URL` - PostgreSQL connection
- `REDIS_URL` - Redis for caching/sessions
- `JWT_SECRET` - Authentication
- `OPENAI_API_KEY` - Default embeddings/LLM
- Storage and vector DB credentials as needed

## Project Structure

```
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Config, auth, security
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   │   ├── ingestion/  # Data ingestion pipeline
│   │   │   ├── embedding/  # Embedding providers
│   │   │   ├── vectorstore/# Vector DB abstraction
│   │   │   ├── retrieval/  # Retrieval engine
│   │   │   ├── llm/        # LLM orchestration
│   │   │   └── integrations/# BYOI connectors
│   │   └── workers/        # Background tasks
│   └── tests/
├── frontend/               # Next.js 14 App Router
│   ├── app/
│   ├── components/
│   └── lib/
├── docker-compose.yml
├── .github/workflows/      # CI/CD
└── k8s/                   # Kubernetes manifests (optional)
```

## License

MIT
