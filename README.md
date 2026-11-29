# TravelMind AI

TravelMind AI is a full-stack, containerized multi-agent travel planner built with FastAPI, LangGraph, PostgreSQL, React, TypeScript, and Vite.

## Project description

- [Project description PDF](./doc/TravelMind_AI_Project_Description.pdf)
- [Editable HTML source](./doc/TravelMind_AI_Project_Description.html)

## Features

- Five-agent LangGraph workflow with validation, parallel specialist research, aggregation, consistency checks, replanning, and final output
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
    CV -->|Valid| FP[Final Travel Plan]
    RP --> FP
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
    CV -->|Complete| F[Final Travel Plan]
    RP --> F
    F --> END
```

The three specialist research branches execute in the graph's parallel fan-out, after which the budget agent combines state from the branch results. Individual outputs are persisted in the `agent_results` table and the coordinator assembles specialist findings into the final itinerary.

## Data model

- `trips`: user travel request and execution status
- `agent_results`: JSON result and status for each agent
- `itineraries`: final JSON plan and estimated total cost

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

Backend tests use demo LLM behavior and do not require paid API calls:

```powershell
cd backend
python -m pip install -r requirements.txt
python -m pytest -q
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
