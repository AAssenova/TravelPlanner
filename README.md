# TravelMind AI

TravelMind AI is a full-stack, containerized multi-agent travel planner built with FastAPI, LangGraph, PostgreSQL, React, TypeScript, and Vite.

## Project description

- [Project description PDF](./doc/TravelMind_AI_Project_Description.pdf)
- [Editable HTML source](./doc/TravelMind_AI_Project_Description.html)

## Features

- Five-agent LangGraph workflow with validation, parallel specialist research, aggregation, consistency checks, replanning, and final output
- Human review checkpoint to approve, request revisions to, or reject each generated trip draft before it is finalized
- Separate course-concepts assistant with PDF-grounded retrieval, page references, conversation-thread memory, and a safe arithmetic tool
- Real-time workflow status cards connected to backend execution state
- PostgreSQL persistence for trips, agent results, and itineraries
- REST API with Pydantic validation
- Local Ollama, OpenAI, and clearly labeled demo/fallback modes
- Responsive React interface for creating, viewing, and deleting trips
- Docker Compose startup for frontend, backend, and PostgreSQL

## Architecture

```mermaid
flowchart LR
    U[React UI] -->|POST /api/trips| API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> WF[LangGraph Workflow]
    WF --> C[Coordinator]
    C --> D[Destination Agent]
    C --> A[Accommodation Agent]
    C --> I[Activities Agent]
    D --> B[Budget Agent]
    A --> B
    I --> B
    B --> AGG[Aggregation]
    AGG --> CV[Consistency Validation]
    CV -->|Missing result| RP[Replanning]
    CV -->|Valid| DRAFT[Draft Itinerary]
    RP --> DRAFT
    DRAFT --> REVIEW{Human review}
    REVIEW -->|Revise| DRAFT
    REVIEW -->|Approve| FP[Final Travel Plan]
    REVIEW -->|Reject| DONE[Rejected]
    FP --> DB
```

## LangGraph workflow

```mermaid
flowchart TD
    START --> V[Travel Request Validation]
    V --> C[Travel Coordinator]
    C --> D[Destination Research]
    C --> AC[Accommodation]
    C --> ACT[Activities & Itinerary]
    D --> B[Budget Optimization]
    AC --> B
    ACT --> B
    B --> AG[Result Aggregation]
    AG --> CV[Consistency Validation]
    CV -->|Missing or inconsistent| RP[Replanning]
    CV -->|Complete| D[Draft itinerary]
    RP --> D
    D --> H{Human review}
    H -->|Revise with feedback| R[Revise draft]
    R --> H
    H -->|Approve| F[Final travel plan]
    H -->|Reject| X[Rejected]
    F --> END
    X --> END
```

The three specialist research branches execute in the graph's parallel fan-out, after which the budget agent combines state from the branch results. Individual outputs are persisted in the `agent_results` table and the coordinator assembles specialist findings into the final itinerary.

## Course concepts assistant

The **AI course helper** is separate from trip planning. It retrieves passages from the configured lecture PDF using Chroma vector search and adds source page numbers to its responses. A calculator tool handles explicitly requested basic arithmetic. LangGraph checkpoints associate follow-up questions with the browser's conversation thread ID; these checkpoints are held in memory and are cleared when the backend restarts.

The lecture PDF is a local input and is intentionally not included in the repository. Copy it into the ignored `knowledge_base` folder, or set `RAG_PDF_DIRECTORY` in your local `.env` to the host folder containing the PDF. Keep `RAG_PDF_PATH` set to the matching path inside the container. For the default filename and mount, the container path is `/knowledge_base/07.LangChain-Memory-Human-Loop.pdf`. The backend mounts that folder read-only and stores the vector index in the `rag_index` Docker volume.

On Windows, use a Compose-compatible path in `.env`, for example `RAG_PDF_DIRECTORY=C:/Users/your-name/Documents/course-pdfs`. Set it to the folder containing the configured PDF filename, not to the PDF file itself.

With the default settings, local Ollama must be running with both the configured chat model and the `nomic-embed-text` embedding model downloaded:

```powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

If the PDF is unavailable, the assistant reports a service error rather than fabricating a grounded answer. Without an enabled chat model, it can still return the retrieved passages and citations.

## Data model

- `trips`: user travel request and execution status
- `agent_results`: JSON result and status for each agent
- `itineraries`: draft or final JSON plan, estimated total cost, and review status

## Start with Docker

1. Copy the environment template:

```powershell
Copy-Item .env.example .env
```

2. To use the free local model, install [Ollama](https://ollama.com/download) on your computer, open it, then download the configured model:

```powershell
ollama pull llama3.2:3b
```

Compose connects from the backend container to Ollama's OpenAI-compatible local endpoint at `host.docker.internal:11434/v1`. Keep `LLM_PROVIDER=ollama` in `.env`. If Ollama is listening on a different address, change `OLLAMA_BASE_URL`.

3. Start the app:

```powershell
docker compose up --build
```

4. Open:

- Frontend: http://localhost:5173
- API documentation: http://localhost:8000/docs
- PostgreSQL: localhost:5432

Stop containers:

```powershell
docker compose down
```

Database content remains in the `postgres_data` Docker volume. Remove it explicitly with `docker compose down -v` if a clean database reset is required.

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `POSTGRES_DB` | PostgreSQL database | `travelmind` |
| `POSTGRES_USER` | PostgreSQL user | `travelmind` |
| `POSTGRES_PASSWORD` | PostgreSQL password | `travelmind` |
| `DATABASE_URL` | Backend SQLAlchemy URL | Compose-generated |
| `LLM_PROVIDER` | `ollama`, `openai`, or `demo` | `ollama` |
| `OLLAMA_BASE_URL` | Ollama server URL visible from backend container | `http://host.docker.internal:11434` |
| `OLLAMA_MODEL` | Model downloaded in Ollama | `llama3.2:3b` |
| `OLLAMA_EMBEDDING_MODEL` | Embedding model downloaded in Ollama | `nomic-embed-text` |
| `RAG_EMBEDDING_PROVIDER` | `ollama` or `openai` vector embeddings provider | `ollama` |
| `RAG_EMBEDDING_MODEL` | OpenAI embedding model when that provider is selected | `text-embedding-3-small` |
| `RAG_PDF_DIRECTORY` | Host directory mounted read-only for the course PDF | `./knowledge_base` |
| `RAG_PDF_PATH` | PDF path inside the backend container | `/knowledge_base/07.LangChain-Memory-Human-Loop.pdf` |
| `RAG_CHROMA_PATH` | Persistent Chroma index path inside the container | `/data/chroma` |
| `OPENAI_API_KEY` | Required only when `LLM_PROVIDER=openai` | Empty |
| `OPENAI_MODEL` | Configurable model name | `gpt-4o-mini` |
| `CORS_ORIGINS` | Allowed frontend origins | Local ports |
| `VITE_API_URL` | Frontend API base URL | `http://localhost:8000` |

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/trips` | Create and start a trip |
| GET | `/api/trips` | List trips |
| GET | `/api/trips/{id}` | Retrieve trip metadata |
| DELETE | `/api/trips/{id}` | Delete trip and related records |
| GET | `/api/trips/{id}/status` | Get workflow progress |
| GET | `/api/trips/{id}/results` | Get final plan and agent results |
| POST | `/api/trips/{id}/review` | Approve, revise, or reject a draft itinerary |
| GET | `/api/knowledge/status` | Check PDF and model configuration |
| POST | `/api/knowledge/chat` | Ask a question grounded in the configured PDF |

Example request:

```json
{
  "destination": "Rome",
  "departure_date": "2026-12-10",
  "return_date": "2026-12-14",
  "travelers": 2,
  "budget": 600,
  "currency": "EUR",
  "interests": ["History", "Food", "Architecture", "Walking"],
  "accommodation_preference": "Budget hotel",
  "travel_style": "Relaxed"
}
```

## Running tests

Backend tests use demo LLM behavior and do not require paid API calls. With the Compose backend running:

```powershell
docker compose exec backend python -m pytest -q
```

Frontend build:

```powershell
cd frontend
npm install
npm run build
```

## Data quality and demo mode

Accommodation and itinerary values are clearly identified as estimates or AI-generated examples. The application does not claim live availability, booking confirmations, verified hotel prices, or verified opening hours. The OpenStreetMap link is optional external location navigation only.

If Ollama is unavailable or the selected model is not downloaded, agents use labeled demo fallback responses. Ollama generates responses locally without a paid API subscription, but model downloads require internet access and use your computer's storage and memory. To use OpenAI instead, set `LLM_PROVIDER=openai` and provide an API key; API usage may incur charges.
