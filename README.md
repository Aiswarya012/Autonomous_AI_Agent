# Local AI DevOps Log Analyzer

A production-style, fully offline AI system that analyzes application and system logs using a local LLM, RAG-based incident retrieval, and a multi-step decision workflow.

No external APIs. No cloud dependencies. Everything runs locally.

## Architecture

```
┌─────────────┐     ┌──────────────────────────────────────────────────┐
│   Client     │     │              LangGraph Workflow                  │
│  (curl/UI)   │────▶│                                                  │
└─────────────┘     │  classify_log ──▶ retrieve_context ──▶ analyze   │
       │            │       │                │                  │       │
       │            │       ▼                ▼                  ▼       │
       │            │   Category          FAISS             LLM +      │
       │            │   Detection         Search            Context    │
       │            │                        │                  │       │
       │            │              decide_severity ◀────────────┘       │
       │            │                     │                             │
       │            │              suggest_action                       │
       │            │                     │                             │
       │            └─────────────────────┼────────────────────────────┘
       │                                  │
       ◀──────────────────────────────────┘
                  Structured JSON Response
```

## Tech Stack

| Component | Technology |
|---|---|
| LLM | Ollama (mistral) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Vector Store | FAISS |
| Workflow Engine | LangGraph |
| Backend | FastAPI |
| Config | Pydantic Settings + YAML |
| Containerization | Docker |
| Language | Python 3.11 |

## Project Structure

```
Autonomous_AI_Agent/
├── configs/
│   └── config.yaml                 # Centralized configuration
├── data/
│   └── knowledge_base/
│       └── incidents.json          # 20 real-world incident records
├── logs/                           # Runtime logs (gitignored)
│   ├── app.log                     # Application logs (rotating, 10MB)
│   └── analysis.jsonl              # Audit trail (rotating, 50MB)
├── scripts/
│   ├── test_llm.py                 # LLM connectivity test
│   └── test_rag.py                 # RAG retrieval test
├── src/
│   ├── config/
│   │   └── settings.py             # Pydantic settings with YAML + env var support
│   ├── middleware/
│   │   └── request_logger.py       # HTTP request/response logging middleware
│   ├── models/
│   │   ├── schemas.py              # API request/response Pydantic models
│   │   └── state.py                # LangGraph shared state definition
│   ├── routes/
│   │   └── analyze.py              # POST /api/v1/analyze endpoint
│   ├── services/
│   │   ├── analyzer_service.py     # Workflow orchestrator
│   │   ├── audit_logger.py         # JSONL audit trail with rotation
│   │   ├── graph_nodes.py          # 5 LangGraph node functions
│   │   ├── llm_service.py          # Async Ollama HTTP client
│   │   ├── rag_service.py          # FAISS index + embedding service
│   │   └── workflow.py             # LangGraph state graph definition
│   └── main.py                     # FastAPI app entry point
├── tests/
├── Dockerfile                      # Multi-stage, production-hardened
├── docker-compose.yaml             # App container + native Ollama
├── pyproject.toml                  # Project metadata + tool configs
├── requirements.txt                # Pinned dependencies (CPU-only PyTorch)
├── .gitignore
└── .dockerignore
```

## How It Works

### LangGraph Workflow

Each log analysis request flows through a 5-node decision graph:

| Node | Purpose | LLM Call |
|---|---|---|
| `classify_log` | Categorizes the log (network, database, security, system, etc.) | Yes |
| `retrieve_context` | FAISS similarity search against 20 known incidents | No |
| `analyze_issue` | LLM analysis enriched with RAG context from similar past incidents | Yes |
| `decide_severity` | Determines severity (low/medium/high) and root cause | Yes |
| `suggest_action` | Generates a specific fix and recommended immediate action | Yes |

### RAG Pipeline

- **Embedding Model**: `all-MiniLM-L6-v2` (80MB, runs locally)
- **Vector Store**: FAISS `IndexFlatL2` with L2 distance
- **Knowledge Base**: 20 real-world incidents covering nginx, postgres, redis, kubernetes, docker, SSH, OOM, SSL, kafka, elasticsearch, and more
- **Retrieval**: Top-3 similar incidents injected into LLM prompt as context

### API Response

```json
{
  "log": "ERROR [redis] MISCONF Redis is configured to save RDB snapshots...",
  "model": "mistral",
  "category": "database",
  "explanation": "Redis is unable to save RDB snapshots due to disk persistence issue",
  "possible_causes": [
    "Disk full on /var/lib/redis",
    "Physical disk developing bad sectors",
    "I/O errors or file system corruption"
  ],
  "severity": "medium",
  "root_cause": "Disk space issue preventing Redis from saving RDB snapshots",
  "suggested_fix": "Free disk space or extend volume. Configure Redis maxmemory policy.",
  "action": "Check available disk space using df -h. Set up disk monitoring alerts.",
  "similar_incidents": [
    {
      "id": "INC003",
      "log": "ERROR [redis] MISCONF Redis is configured to save RDB snapshots...",
      "root_cause": "Disk full on /var/lib/redis, RDB snapshot write failed",
      "severity": "high",
      "fix": "Free disk space or extend volume. Check with df -h.",
      "similarity_score": 0.9987
    }
  ]
}
```

## Setup

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com/) installed and running
- mistral model pulled: `ollama pull mistral`

### Local Development

```bash
# Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Verify Ollama is running
ollama list

# Start the server
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### Docker

Requires Ollama running natively on the host machine.

```bash
# Start the containerized app
docker compose up --build

# App available at http://localhost:8000
```

The Docker setup uses `host.docker.internal` to reach the native Ollama instance, avoiding the memory overhead of running Ollama inside a container.

## API Endpoints

### `POST /api/v1/analyze`

Analyze a log entry.

**Request:**
```bash
curl -s -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"log": "ERROR [nginx] upstream timed out (110: Connection timed out)"}'
```

**Response:** Structured JSON with category, explanation, possible causes, severity, root cause, suggested fix, action, and similar past incidents.

### `GET /health`

Health check endpoint.

```bash
curl http://localhost:8000/health
# {"status": "ok", "model": "mistral"}
```

### `GET /docs`

Interactive Swagger UI at `http://localhost:8000/docs`.

## Testing

### Test LLM Connectivity

```bash
python scripts/test_llm.py
```

Sends a sample nginx error log to Ollama and prints the analysis.

### Test RAG Retrieval

```bash
python scripts/test_rag.py
```

Builds the FAISS index and runs 4 test queries, showing top-2 matches with similarity scores for each.

## Configuration

### YAML Config (`configs/config.yaml`)

```yaml
llm:
  base_url: "http://localhost:11434"
  model: "mistral"
  temperature: 0.3
  timeout: 120

server:
  host: "0.0.0.0"
  port: 8000

logging:
  level: "INFO"
  log_dir: "logs"
  log_file: "app.log"
  analysis_log_file: "analysis.jsonl"
```

### Environment Variable Overrides

Environment variables take precedence over YAML config:

| Variable | Purpose | Example |
|---|---|---|
| `OLLAMA_BASE_URL` | Ollama server URL | `http://host.docker.internal:11434` |
| `LLM_MODEL` | Model name | `mistral` |
| `LOG_LEVEL` | Logging level | `INFO` |

## Logging and Monitoring

### Application Logs (`logs/app.log`)

Rotating file handler (10MB max, 5 backups). Captures:
- HTTP request/response traces with request ID and duration
- LLM call metadata (model, token count, duration)
- RAG retrieval results
- Graph node execution flow

### Audit Trail (`logs/analysis.jsonl`)

Rotating JSONL file (50MB max, 10 backups). One JSON object per analysis:

```json
{
  "timestamp": "2026-04-07T06:50:21.730000+00:00",
  "input_log": "ERROR [redis] MISCONF...",
  "category": "database",
  "severity": "medium",
  "root_cause": "Disk space issue...",
  "suggested_fix": "Free disk space...",
  "action": "Check available disk space...",
  "similar_incident_ids": ["INC003", "INC015", "INC010"]
}
```

### Request Tracing

Every HTTP response includes:
- `X-Request-ID`: Unique request identifier
- `X-Duration-MS`: Request processing time in milliseconds

## Docker Production Hardening

| Feature | Detail |
|---|---|
| Multi-stage build | Build dependencies in builder stage, copy only site-packages to slim final image |
| CPU-only PyTorch | `--extra-index-url https://download.pytorch.org/whl/cpu` saves ~1.5GB |
| Non-root user | Runs as `appuser` with minimal permissions |
| Health check | `curl -f http://localhost:8000/health` every 30s |
| Pinned dependencies | All versions locked in `requirements.txt` for reproducible builds |
| Memory limit | 2GB cap via Docker Compose `deploy.resources.limits` |
| Log persistence | `logs/` volume-mounted to host |
| Dependency caching | `requirements.txt` layer cached; code changes don't re-download deps |

## Knowledge Base

The system includes 20 pre-built incident records covering:

| Category | Incidents |
|---|---|
| Network | Nginx upstream timeout, HAProxy backend down, SSL handshake failure |
| Database | PostgreSQL WAL corruption, Redis RDB failure, MySQL InnoDB corruption, Elasticsearch split-brain |
| Security | SSH brute force, PAM authentication failure |
| System | OOM killer, disk SMART errors |
| Application | Celery connection refused, Gunicorn worker timeout, Python permission error |
| Orchestration | Kubernetes CrashLoopBackOff |
| Container | Docker port conflict |
| CI/CD | Jenkins Metaspace OOM |
| Monitoring | Prometheus disk full |
| Messaging | Kafka partition leader loss |
| Webserver | Apache redirect loop |

New incidents can be added to `data/knowledge_base/incidents.json`. Rebuild the FAISS index by deleting `data/faiss_index/` and restarting the server.
