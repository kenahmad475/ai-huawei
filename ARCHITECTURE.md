# AI Agent Mission Control v3 — architecture

```mermaid
flowchart TD
  U[Browser via SSH tunnel] --> A[FastAPI + bounded queue]
  A --> G[LangGraph: plan / specialist / finish]
  G -->|A2A 0.3 card + message/send| C[Cloud agent]
  G -->|A2A| R[Research agent]
  G -->|A2A| D[Data agent]
  G -->|A2A| V[DevOps agent]
  C --> MC[MCP stdio cloud tool]
  R --> MR[MCP stdio retrieval tool]
  D --> MD[MCP stdio CSV tool]
  V --> MV[MCP stdio log tool]
  MC --> S[Host read-only snapshot]
  MV --> S
  MD --> CSV[Deterministic statistics]
  MR --> E[Nomic embedding via Ollama]
  MR --> Q[(Qdrant cosine search)]
  A -->|Explicit upload| R
  R -->|Chunk, embed, index| Q
  G --> M[Chat model provider]
  C --> M
  R --> M
  D --> M
  V --> M
  M --> O[Qwen on Ollama or external API]
  G --> B[(SQLite history, memory, graph snapshots)]
  P[Prometheus] --> A
  F[Grafana] --> P
  H[Host systemd collector] --> S
```

## Execution lifecycle
1. Input validation and explicit action policy. Destructive requests denied; sensitive actions yield manual approval checklist only.
2. Queue (8 waiting, 1 active default, maximum 2). LLM returns a JSON list of specialist IDs; fixed allowlist and maximum 4 unique agents. Direct agent selection bypasses planning. Tool-only mode uses deterministic routing.
3. LangGraph `StateGraph` conditional edges advance cursor until plan exhausted (maximum four specialist visits, recursion limit 12). Per-node audit snapshots in SQLite `graph_steps` and events. These are **not** a LangGraph durable checkpointer; interrupted tasks cannot resume automatically.
4. Orchestrator fetches agent card from fixed internal hostname; sends JSON-RPC `message/send` with A2A DataPart. Specialist invokes a separate local MCP subprocess: `initialize`, `notifications/initialized`, `tools/list`, `tools/call`. Discovered tool must match hard allowlist; no dynamic command execution. Optional `AGENT_TRANSPORT=http` uses original REST transport but still MCP tools.
5. Worker returns structured evidence; interpretation calls chat provider. Later specialists receive previous results and same-session memory. Synthesis is generated from findings. Failures preserve evidence when available; connection retries bounded, partial results identified.
6. Research retrieval: explicit lexical baseline uses built-in notes; default semantic uses Nomic 768-dimensional embeddings with query/document prefixes, Qdrant cosine distance, top 3, seed plus session-scope filter. PDF/TXT/MD ingestion is explicit UI/API, not model tool. Chunks have deterministic IDs and source/page metadata. Embedding model mismatch fails; no silent fallback. Retrieved text is untrusted.
7. Metrics include tasks, queue, model latency, reported tokens, host utilization, MCP/A2A counts and evaluation recall@3. Timeline is observable execution, not private reasoning.

## Stack / boundaries
| Layer | Implementation |
|---|---|
| UI/API | V1 browser JS and FastAPI, enhanced knowledge/evaluation panels |
| Orchestration | LangGraph 0.6.6 default; explicit native compatibility graph for diagnostic tests |
| Agent protocol | A2A 0.3 synchronous Message subset; original HTTP fallback |
| Tool protocol | Minimal MCP 2025-06-18 stdio implementation; not official SDK or full conformance certified |
| Chat | Qwen2.5 3B quantized, Ollama; optional compatible external API |
| Retrieval | Qdrant v1.15.4, Nomic v1.5, lexical baseline, pypdf |
| State | Existing SQLite, graph audit table, persistent Qdrant storage |
| Observability | Existing Prometheus/Grafana + protocol and recall metrics |
| Host | Scoped read-only collector, no mounted Docker socket, no cloud credentials |

Three Compose networks: agents/inference, monitoring, internal vector; only API and research join vector. Default dashboard and monitors bind loopback. No agent, vector or inference ports published. Shared classroom access; session identifiers are **not authorization**. No production hardening, no full A2A/MCP interoperability certification, no automated infra changes, no durable queue or automatic graph resume. No OpenTelemetry or Langfuse stack; metrics and task-correlated events serve introductory observability.

## Concepts
MCP = agent-to-tool standard, A2A = agent-to-agent standard, RAG = retrieve context before generation, embeddings = numeric semantic representation, inference = runtime use of trained weights, memory = bounded prior successful task context, orchestration = controlled workflow and handoffs, HITL = human approval policy, evaluation = compare observed outputs to labeled evidence. See V2_UPGRADE_GUIDE.md for official documentation references and experiments.
