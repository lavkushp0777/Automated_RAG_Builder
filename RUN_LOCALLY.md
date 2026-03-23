# Run Locally - Step by Step

## Prerequisites

- **Python 3.11+** – [Download](https://www.python.org/downloads/)
- **Node.js 20+** – [Download](https://nodejs.org/)
- **PostgreSQL & Redis** – Use **Docker Desktop** (easiest) or install manually
- **OpenAI API Key** – Get from [platform.openai.com](https://platform.openai.com/api-keys)

---

## Step 1: Start PostgreSQL & Redis

**You need these running for the app to work.**

### Option A: Docker Desktop (Recommended – Easiest)

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/)
2. Start Docker, then in PowerShell:

```powershell
docker run -d --name rag-postgres -p 5432:5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=rag_builder postgres:16-alpine
docker run -d --name rag-redis -p 6379:6379 redis:7-alpine
```

### Option B: Install PostgreSQL & Redis on Windows

- **PostgreSQL:** [Download](https://www.postgresql.org/download/windows/) → Install → Create database `rag_builder`
- **Redis:** [Memurai](https://www.memurai.com/) (Redis-compatible for Windows) or use [WSL](https://docs.microsoft.com/en-us/windows/wsl/) with Redis

---

## Step 2: Backend Setup

```powershell
cd backend

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Python 3.13: Use requirements-py313.txt (older pydantic needs Rust)
# Python 3.11/3.12: Use requirements-windows.txt
pip install -r requirements-py313.txt

# Copy env file (if not exists)
copy ..\.env.example .env

# Edit .env and add your OPENAI_API_KEY
notepad .env
```

**Important:** Open `.env` and set:
```
OPENAI_API_KEY=sk-your-key-here
```

---

## Step 3: Run the Backend

```powershell
# From backend folder, with venv activated
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Keep this terminal open. You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

---

## Step 4: Frontend Setup (New Terminal)

```powershell
cd frontend

# Install dependencies
npm install

# Create env file
echo NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1 > .env.local

# Run dev server
npm run dev
```

---

## Step 5: Open the App

- **Frontend:** http://localhost:3000  
- **API Docs:** http://localhost:8000/api/docs  

1. Click **Register** and create an account  
2. Create a **Workspace**  
3. Create a **Dataset**  
4. Upload documents or add a URL  
5. Go to **Chat** and ask questions!

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `Connection refused` to PostgreSQL | Ensure Docker container is running: `docker ps` |
| `OPENAI_API_KEY` error | Add your key to `backend/.env` |
| Port 5432/6379 in use | Stop other services or change ports in `.env` |
| `ModuleNotFoundError` | Ensure you're in `backend/` with venv activated |
