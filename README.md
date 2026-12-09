# OpsGenie-Lite: Agentic AI Assistant for Data Center Incident Triage

OpsGenie-Lite is an end-to-end, production-grade agentic AI assistant designed to triage data center infrastructure and microservice incidents. It correlates alerts across topological boundaries, interrogates live and synthetic telemetry, queries historical incident repositories for verified solutions, formulates evidence-backed root-cause hypotheses, calculates deterministic operational risk scores (0–100), and recommends safe, prioritized remediation actions.

---

## Architecture Overview

```mermaid
flowchart TD
    UI[React Operations Dashboard\nVite + Tailwind + Recharts] -->|REST API| API[FastAPI Application]
    API --> Worker[Asyncio Investigation Worker\nPer-Incident Concurrency Locking]
    
    subgraph LangGraph Investigation Workflow
        N1[1. Load Incident] --> N2[2. Collect Telemetry & Alerts]
        N2 --> N3[3. Correlate Alerts]
        N3 --> C1{Include Historical?}
        C1 -->|Yes| N4[4. Retrieve Historical Incidents]
        C1 -->|No / Skip| C2{Include Diagnostics?}
        N4 --> C2
        C2 -->|Yes| N5[5. Execute Diagnostic Tools]
        C2 -->|No / Skip| N6[6. Generate Hypotheses]
        N5 --> N6
        N6 --> N7[7. Validate Hypotheses & Evidence]
        N7 --> N8[8. Deterministic Risk Assessment]
        N8 --> N9[9. Remediation Recommendations]
        N9 --> N10[10. Validate Report Schema]
        N10 --> N11[11. Persist Report & Audit Trail]
        N11 --> N12[12. Mark Investigation Completed]
    end

    Worker --> LangGraph
    LangGraph --> Repositories[(Persistence Layer\nIn-Memory / MongoDB Atlas)]
    LangGraph --> ToolRegistry[Approved Diagnostic Tools Registry]
    LangGraph --> RiskService[Deterministic Risk Engine: 0-100]
    LangGraph --> HistoricalService[Multi-Attribute Similarity Engine]
    LangGraph --> LLMOrRules[Provider Abstraction: Rules-Based / LLM]
```

---

## Directory Structure

```
ops-genie-lite/
├── backend/
│   ├── app/
│   │   ├── main.py                          # FastAPI application and lifespan management
│   │   ├── core/
│   │   │   ├── config.py                    # Pydantic Settings and environment configuration
│   │   │   └── logging.py                   # Structured logging setup
│   │   ├── models/                          # Internal entity definitions
│   │   ├── schemas/
│   │   │   ├── common.py                    # Metrics, evidence, and audit events schemas
│   │   │   ├── alert_schema.py              # Alert schemas
│   │   │   ├── incident_schema.py           # Incident schema and filtering models
│   │   │   └── investigation_schema.py      # Investigation requests, reports, risk schemas
│   │   ├── repositories/
│   │   │   ├── interfaces.py                # Abstract repository contracts
│   │   │   ├── in_memory.py                 # Concurrency-safe in-memory repository
│   │   │   ├── mongo.py                     # MongoDB Atlas persistent repository
│   │   │   └── __init__.py                  # Dynamic repository factory with fallback
│   │   ├── data/
│   │   │   └── synthetic_seeds.py           # Deterministic data center incident scenarios
│   │   ├── services/
│   │   │   ├── incident_service.py          # Incident querying and dataset initialization
│   │   │   ├── correlation_service.py       # Time-window & topological alert correlation
│   │   │   ├── risk_service.py              # Deterministic risk engine (0-100 score)
│   │   │   ├── historical_service.py        # Multi-attribute similarity matching
│   │   │   ├── investigation_service.py     # Lifecycle, concurrency locks, report delivery
│   │   │   └── notification_service.py      # Optional safe SMTP notifications
│   │   ├── agents/
│   │   │   ├── state.py                     # Typed LangGraph investigation state
│   │   │   ├── tools.py                     # Strict approved diagnostic tool registry
│   │   │   ├── nodes.py                     # 12 explicit LangGraph node implementations
│   │   │   ├── graph.py                     # StateGraph compilation and conditional edges
│   │   │   ├── rules_engine.py              # Deterministic domain-specific inference engine
│   │   │   └── llm_provider.py              # Configurable LLM provider with rules fallback
│   │   ├── workers/
│   │   │   └── investigation_worker.py      # Background worker with job concurrency locking
│   │   └── api/
│   │       ├── router.py                    # Master v1 API router
│   │       └── routes/
│   │           ├── health.py                # System health and provider status
│   │           ├── incidents.py             # Incident endpoints and investigation launcher
│   │           ├── alerts.py                # Alert ingestion and query routes
│   │           └── investigations.py        # Status polling and action approval endpoints
│   ├── tests/
│   │   ├── conftest.py                      # Isolated test fixtures
│   │   └── test_triage_flow.py              # Comprehensive test suite (23 test scenarios)
│   ├── pytest.ini                           # Pytest configuration
│   ├── requirements.txt                     # Backend Python dependencies
│   └── .env.example                         # Backend environment template
├── frontend/
│   ├── index.html                           # Application entry HTML
│   ├── package.json                         # Node dependencies (React 18, Vite, Lucide, Recharts)
│   ├── tsconfig.json                        # Root TypeScript config
│   ├── tsconfig.app.json                    # Frontend TypeScript compiler settings
│   ├── vite.config.ts                       # Vite bundler configuration
│   ├── tailwind.config.js                   # Tailwind dark data center theme
│   ├── postcss.config.js                    # PostCSS processor config
│   └── src/
│       ├── main.tsx                         # React root mount
│       ├── App.tsx                          # Core application router and state
│       ├── index.css                        # NOC dashboard styling
│       ├── types/api.ts                     # TypeScript schemas matching backend models
│       ├── services/api.ts                  # Typed REST API client
│       ├── components/
│       │   ├── Navbar.tsx                   # Top navigation with live backend health pill
│       │   ├── SeverityBadge.tsx            # Color-coded severity badge
│       │   ├── StatusBadge.tsx              # Incident / investigation status badge
│       │   ├── RiskGauge.tsx                # SVG risk score gauge with factor breakdown
│       │   ├── GraphWorkflowStepper.tsx     # 12-stage visual LangGraph stepper
│       │   ├── HypothesisList.tsx           # Hypotheses with confidence & evidence
│       │   ├── RecommendationList.tsx       # Remediations with interactive approvals
│       │   ├── DiagnosticCards.tsx          # Tool execution telemetry cards
│       │   ├── HistoricalMatches.tsx        # Similarity matches with past resolutions
│       │   └── SystemHealthModal.tsx        # Runtime diagnostic modal
│       └── views/
│           ├── OverviewView.tsx             # Operations dashboard with Recharts metrics
│           ├── IncidentsView.tsx            # Incident Explorer with filters and launch modal
│           └── InvestigationView.tsx        # Real-time investigation workspace
├── .env.example                             # Root environment variable template
└── README.md                                # Comprehensive documentation
```

---

## Prerequisites

- **Python**: Version `3.10+` (Tested on Python `3.11.9`)
- **Node.js**: Version `18+` (Tested on Node `24.20.0` with `npm 11.19.0`)
- **OS**: Windows, macOS, or Linux

---

## Environment Setup

1. Copy the `.env.example` file to create `.env`:
   ```bash
   cp .env.example .env
   ```

2. Configuration variables:
   ```env
   APP_ENV=development
   API_HOST=127.0.0.1
   API_PORT=8000
   FRONTEND_ORIGIN=http://localhost:5173

   # Optional MongoDB Atlas URI (leave blank for high-performance in-memory mode)
   MONGODB_URI=
   MONGODB_DATABASE=opsgenie_lite

   # LLM Provider: 'rules' (default zero-credential mode), 'openai', 'gemini'
   LLM_PROVIDER=rules
   LLM_API_KEY=
   LLM_MODEL=gpt-4o-mini
   LLM_TIMEOUT_SECONDS=30

   # CORS
   CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

   # Optional SMTP Notifications (disabled unless all fields are provided)
   SMTP_HOST=
   SMTP_PORT=587
   SMTP_USERNAME=
   SMTP_PASSWORD=
   SMTP_FROM=
   NOTIFICATION_EMAIL=
   ```

---

## Running the Application

### 1. Start the Backend API

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
The backend API will start at: `http://127.0.0.1:8000`
- Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/api/v1/health`

### 2. Start the React Frontend

In a separate terminal:
```bash
cd frontend
npm install
npm run dev
```
The frontend dashboard will be available at: `http://localhost:5173`

---

## Running Automated Tests

Run the complete backend test suite covering all 23 scenarios (without external credentials):

```bash
cd backend
python -m pytest tests -v
```

Run the frontend TypeScript checks and production bundle build:

```bash
cd frontend
npm run build
```

---

## Database Configuration

### In-Memory Mode (Default Fallback)
If `MONGODB_URI` is left blank or the connection fails, OpsGenie-Lite automatically activates its high-performance in-memory repository. This repository provides:
- Complete concurrency locking via `asyncio.Lock`.
- Full query filtering, regex search, and pagination.
- Multi-report preservation: force refresh creates new reports without deleting earlier history.
- Zero external database requirements.

### MongoDB Atlas Configuration
To connect to MongoDB Atlas:
1. Create a MongoDB Atlas cluster and database (e.g., `opsgenie_lite`).
2. Set `MONGODB_URI` in `.env`:
   ```env
   MONGODB_URI=mongodb+srv://<username>:<password>@cluster.mongodb.net/?retryWrites=true&w=majority
   MONGODB_DATABASE=opsgenie_lite
   ```
3. Restart the backend. OpsGenie-Lite will automatically create unique indexes for incidents, alerts, investigations, and reports.
4. If the connection fails, it safely falls back to in-memory mode without crashing.

---

## LLM Provider Configuration & Rules-Based Fallback

OpsGenie-Lite features a provider abstraction that supports:
1. **Deterministic Rules Engine (`LLM_PROVIDER=rules`)**:
   - The default mode.
   - Requires **no API keys** or external network requests.
   - Generates verified, domain-specific hypotheses and safe remediation recommendations using deterministic logic.
   - Guaranteed reproducible outputs.
2. **External LLM Providers (`openai`, `gemini`, etc.)**:
   - Configured via `LLM_PROVIDER=openai` and `LLM_API_KEY=sk-...`.
   - If an API key is missing or the external API call fails, OpsGenie-Lite automatically falls back to the deterministic rules engine and records `fallback_used: true` with the failure reason in the investigation report.
3. **Safety Guarantee**:
   - The LLM is **never** permitted to fabricate telemetry readings, invent evidence IDs, manufacture historical matches, or overwrite computed deterministic risk scores.

---

## API Endpoints & Request/Response Contracts

### A. Health Check
`GET /api/v1/health`

**Response (HTTP 200)**:
```json
{
  "status": "healthy",
  "api": "online",
  "version": "1.0.0",
  "database": {
    "status": "healthy",
    "mode": "in_memory",
    "connected": true,
    "incident_count": 12,
    "alert_count": 21,
    "investigation_count": 1
  },
  "llm": {
    "configured_provider": "rules",
    "fallback_active": true,
    "mode": "deterministic_rules",
    "model": "gpt-4o-mini"
  },
  "notifications": {
    "smtp_enabled": false,
    "notification_email": null
  },
  "timestamp": "2026-10-14T11:42:32Z"
}
```

### B. Start an Investigation
`POST /api/v1/incidents/{incident_id}/investigate`

**Request Body** (optional):
```json
{
  "force_refresh": false,
  "llm_provider": null,
  "include_historical": true,
  "include_diagnostics": true
}
```

**Response (HTTP 202 Accepted)**:
```json
{
  "investigation_id": "inv_7d80f212980d",
  "incident_id": "inc-cpu-101",
  "status": "queued",
  "status_url": "/api/v1/investigations/inv_7d80f212980d",
  "result_url": "/api/v1/incidents/inc-cpu-101/investigation",
  "message": "Investigation accepted."
}
```

### C. Get Investigation Status
`GET /api/v1/investigations/{investigation_id}`

**Response (HTTP 200)**:
```json
{
  "investigation_id": "inv_7d80f212980d",
  "incident_id": "inc-cpu-101",
  "status": "completed",
  "current_stage": "completed",
  "progress_percentage": 100,
  "created_at": "2026-10-14T11:42:33Z",
  "completed_at": "2026-10-14T11:42:34Z",
  "tool_calls": [
    {
      "tool_name": "get_host_metrics",
      "status": "success",
      "timestamp": "2026-10-14T11:42:33Z",
      "observations": "Retrieved host telemetry stream for dc1-comp-04.us-east.prod..."
    }
  ],
  "errors": [],
  "warnings": [],
  "report_available": true
}
```

### D. Retrieve Latest Investigation Report
`GET /api/v1/incidents/{incident_id}/investigation`

**Response (HTTP 200)**:
```json
{
  "investigation_id": "inv_7d80f212980d",
  "incident_id": "inc-cpu-101",
  "status": "completed",
  "created_at": "2026-10-14T11:42:33Z",
  "completed_at": "2026-10-14T11:42:34Z",
  "executive_summary": "Critical CPU saturation investigation for payment-gateway on dc1-comp-04.us-east.prod...",
  "classification": {
    "category": "Compute",
    "severity": "Critical",
    "service": "payment-gateway",
    "host": "dc1-comp-04.us-east.prod"
  },
  "risk_assessment": {
    "score": 87,
    "category": "Critical",
    "contributing_factors": [
      {
        "factor": "Incident Severity",
        "score": 100.0,
        "weight": 0.25,
        "weighted_score": 25.0,
        "explanation": "Incident baseline severity classified as Critical."
      }
    ],
    "explanation": "Calculated operational risk score of 87/100 (Critical)...",
    "missing_inputs": []
  },
  "hypotheses": [
    {
      "hypothesis_id": "hyp-cpu-01",
      "cause": "Runaway thread execution and concurrency pool exhaustion on payment-gateway",
      "confidence": 0.92,
      "explanation": "Worker pool concurrency hit maximum limit causing thread starvation...",
      "supporting_evidence": [
        "Host CPU saturation observed at 99.2% exceeding 85% operational limit.",
        "Alert 'alt-cpu-101': CPU usage sustained > 99% for 5 minutes"
      ],
      "contradictory_evidence": []
    }
  ],
  "recommendations": [
    {
      "action_id": "rec-cpu-01",
      "title": "Inspect High CPU Thread Traces and Throttling",
      "description": "Capture thread dumps (jstack / py-spy) on dc1-comp-04.us-east.prod...",
      "rationale": "Isolates offending methods or infinite loops without impacting customer traffic.",
      "risk_level": "Low",
      "expected_outcome": "Pinpoints specific thread IDs consuming compute resources.",
      "approval_required": false,
      "status": "recommended"
    }
  ]
}
```

### E. Approve Remediation Action
`POST /api/v1/investigations/{investigation_id}/approve-action/{action_id}`

**Request Body**:
```json
{
  "approved": true,
  "approver": "Lead-SRE-Alice",
  "notes": "Approved for emergency execution during incident window."
}
```

**Response (HTTP 200)**:
```json
{
  "investigation_id": "inv_7d80f212980d",
  "action_id": "rec-cpu-01",
  "status": "approved",
  "approver": "Lead-SRE-Alice",
  "message": "Remediation action rec-cpu-01 was successfully approved."
}
```

---

## Synthetic Data Scenarios

OpsGenie-Lite includes realistic, deterministic synthetic scenarios:

| Incident ID | Infrastructure Component | Host Hardware | Category | Severity | Telemetry Signature | Correlated Alerts |
|---|---|---|---|---|---|---|
| `inc-cpu-101` | Core Payment Service | `dc1-comp-04.us-east.prod` | Compute | Critical | CPU: 99.2%, Load: 34.8 | `alt-cpu-101`, `alt-cpu-102`, `alt-cpu-103` |
| `inc-mem-202` | Redis Cache Cluster | `dc1-cache-02.us-east.prod` | Memory | High | RAM: 96.4%, Swap IO: 4200/s | `alt-mem-201`, `alt-mem-202`, `alt-mem-203` |
| `inc-disk-303` | PostgreSQL Database Primary | `dc2-db-01.us-west.prod` | Storage | Critical | Disk: 95.8%, WAL Rate: 450MB/m | `alt-disk-301`, `alt-disk-302`, `alt-disk-303` |
| `inc-net-404` | Edge API Gateway | `dc1-edge-gw-01.us-east.prod` | Network | High | Drops: 890/s, Retransmits: 14.2% | `alt-net-401`, `alt-net-402`, `alt-net-403` |
| `inc-lat-505` | Inventory Catalog API | `dc1-app-09.us-east.prod` | Application | Medium | P99: 3850ms, 504s: 9.4% | `alt-lat-501`, `alt-lat-502`, `alt-lat-503` |
| `inc-srv-606` | Auth Worker (CrashLoop) | `dc2-k8s-node-14.us-west.prod` | Application | High | Restarts: 18, Available: 0 | `alt-srv-601`, `alt-srv-602`, `alt-srv-603` |
| `inc-thm-707` | Blade Server Chassis | `dc2-blade-08.us-west.prod` | Thermal | Critical | Inlet: 41.5°C, CPU: 98°C, PROCHOT | `alt-thm-701`, `alt-thm-702`, `alt-thm-703` |

---

## Deterministic Risk-Scoring Methodology

Operational risk is deterministically computed from 0 to 100 via a weighted mathematical formula:

$$\text{Risk Score} = \sum_{i=1}^{n} (\text{Score}_i \times \text{Weight}_i)$$

Configured weights:
- **Incident Severity (0.25)**: Critical (100), High (75), Medium (45), Low (20)
- **Correlated Alerts Burden (0.20)**: Evaluates count and severity multipliers
- **Blast Radius & Service Tier (0.20)**: Tier-1 core services (95–100), Tier-2 (65), Tier-3 (35)
- **Telemetry Threshold Violations (0.15)**: Counts severe metric breaches
- **Incident Duration & Escalation (0.10)**: Time elapsed since incident detection
- **Cascading Dependency Failures (0.10)**: Upstream / downstream topology impact

**Score Boundaries**:
- `85 - 100`: **Critical**
- `60 - 84`: **High**
- `30 - 59`: **Medium**
- `0 - 29`: **Low**

---

## Registered Diagnostic Tools & Safety Safeguards

To prevent arbitrary execution and hallucinations, the agent operates under strict safeguards:
1. **Approved Tool Whitelist**:
   - `get_host_metrics`: Retrieves real host telemetry stream.
   - `get_recent_alerts`: Queries alerts targeting the specific host hardware.
   - `check_disk_capacity`: Inspects partition mount usage and WAL generation velocity.
   - `check_cpu_memory_pressure`: Inspects CPU and RAM/swap metrics.
   - `check_network_health`: Queries RX frame drops and TCP retransmission rates.
   - `search_historical_incidents`: Runs deterministic multi-attribute similarity search.
   - `check_service_dependencies`: Inspects topological dependency chains.
2. **Read-Only / Non-Destructive**: Version one recommends actions with risk levels and approval requirements, but never executes destructive commands autonomously.
3. **Audit Trail**: Every diagnostic execution and approval decision logs an immutable `AuditEvent`.

---

## Durability & Known Limitations

1. **In-Process Worker Durability**: In local development, the investigation worker uses an in-process `asyncio.Task` queue. Queued jobs do not persist across hard process crashes. For large distributed production clusters, replace `InvestigationWorker` with Celery, Temporal, or Redis BullMQ.
2. **Vector Search Extension Point**: Historical retrieval currently uses deterministic multi-attribute scoring. An embedding-based vector similarity extension point is designed into `HistoricalService` for optional Atlas Vector Search.
3. **Safe Remediations**: The system requires explicit human operator sign-off (`approval_required=true`) for any disruptive action (e.g., node restarts, cache flushes, pod rollbacks).
