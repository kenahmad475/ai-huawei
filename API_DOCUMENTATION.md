# API reference
FastAPI OpenAPI: http://localhost:8080/docs and /openapi.json through SSH. JSON payloads only, no auth (trusted isolated classroom). Examples run on ECS or laptop tunnel.

| Method | Path | Description |
|---|---|---|
| GET | /health | API process health |
| GET | /api/overview | Agent HTTP health, model availability, host snapshot, status counts, queue |
| GET | /api/tasks | Latest 60 tasks, shared history |
| POST | /api/tasks | Submit, returns 202 and id |
| GET | /api/tasks/{id} | Task result plus chronological events |
| POST | /api/tasks/{id}/approval | `{"approve":true}` or false, no execution |
| GET | /metrics | Prometheus text exposition |

```bash
curl -s http://localhost:8080/api/overview
curl -s -X POST http://localhost:8080/api/tasks -H 'Content-Type: application/json' -d '{"target":"research","prompt":"Explain RAG and orchestration","session":"group01"}'
curl -s http://localhost:8080/api/tasks/PASTE_ID
```
Submit fields: prompt 1–3000 chars, target orchestrator/cloud/research/data/devops, session alphanumeric/_/- 1–64, csv_text optional UTF-8 200KB, action inspect/request_restart/request_delete. `202` queued or policy decision; poll detail. `422` validation; `413` oversized/missing length; `403` foreign Origin; `429` queue full; `507` history cap. Status: queued/running/success/partial/failed/interrupted/awaiting_approval/approved_manual/denied. Partial means some evidence returned, but an agent or synthesis failed. Approval on nonpending task gives 409. No cancel endpoint; bounded deadlines. Task IDs are not access tokens.

Internal worker HTTP (port 8001, never published): GET /health; POST /tool with prompt, csv_text, context; POST /interpret with prompt, context, evidence. Four fixed worker instances each implement own allowlisted operation. Tool errors 422, model errors 503. Ollama API /api/chat and /api/tags; external `/chat/completions`. External provider readiness intentionally unverified until actual call.

## V2 API additions
- GET /api/knowledge/status — mode, embedding readiness and points count.
- POST /api/knowledge/ingest — `{filename,content_base64,session}`; PDF/TXT/MD, max 500 KB, 15 PDF pages, 40 chunks, 200/session and 2000 total. Explicit user action only.
- POST /api/knowledge/search — `{prompt,session,method}` (semantic or lexical).
- POST /api/evaluate/retrieval — same shape; fixed five labeled seed cases, recall@3.
- POST /api/tasks/{id}/evaluate — `{expected_agents:["cloud","research","devops"]}`; precision, recall, F1, exact match.
- GET /api/tasks/{id} additionally returns durable `checkpoints` audit summaries.
- Internal specialist `GET /.well-known/agent-card.json` and `POST /a2a`: A2A 0.3 synchronous message/send DataPart subset. REST /tool retained. MCP subprocess implements 2025-06-18 stdio initialize/list/call. No additional published ports.
