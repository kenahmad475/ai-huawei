> Historical version 2 guide. For v3 use V3_CLASSROOM_GUIDE.md; navigation and deployment filenames have changed.

# Version 2 upgrade and lab additions

## Start here
This is an extension of v1.0, not a replacement of its five agents or monitoring stack. For a new lab use the v2 ZIP on a fresh dedicated ECS. Ubuntu 22.04/24.04, x86-64, 8 vCPU / 16 GiB / 80 GB recommended; 4 vCPU / 8 GiB / 50 GB minimum target (not benchmarked). Local Qwen chat ~1.9 GB and Nomic embedding ~274 MB plus images/packages are downloaded. The default uses LangGraph, A2A 0.3 synchronous messages, MCP 2025-06-18 stdio and semantic Qdrant retrieval. Read TEST_REPORT.md before class.

## Upgrade an existing v1 host
The Compose project name remains `ai-mission-control` deliberately: existing SQLite history, model cache, Grafana and Prometheus volumes stay mounted. Do not run v1 and v2 simultaneously on one host. Schedule downtime and back up the existing `.env`, source and Docker volumes. Stop v1 with its `stop.sh` before copying/extracting v2 into a **different directory**. Copy only the protected v1 `.env` into the v2 directory (do not share it), then `bash deploy.sh` there. Missing new settings are appended; existing provider and ports remain. In-flight queued/running jobs are marked interrupted as in v1. v2 adds `graph_steps` to SQLite and a new `vectors` volume. Never use `docker compose down -v` for migration. Rollback: stop v2, restore saved v1 configuration/source and backup if needed, then v1 deploy; new graph table is additive, but backup is mandatory. Old vector data remains separately. Use only one version's scripts at a time.

## 150–180 minute v2 lesson (pre-cache reference ECS)
| Minutes | Activity | Evidence |
|---|---|---|
| 0–15 | Concepts, ECS, security, tunnel | Architecture + rule screenshot |
| 15–40 | Deploy / verify | all services healthy, actual local model response |
| 40–60 | Individual agents and MCP | MCP initialize, tools/list, tools/call and returned evidence |
| 60–80 | Multi-agent graph & A2A | Agent card, message/send, checkpoints, synthesis |
| 80–105 | Semantic RAG ingestion & comparison | LAB-V2-42 answer with document ID, cosine scores, lexical comparison |
| 105–125 | CSV & evaluation | exact numeric output, route F1, recall@3 |
| 125–145 | Grafana/Prometheus + fault | counters, offline, retry, start/recovery |
| 145–160 | Security & approval | forbidden tool rejected; manual-only approval |
| 160–180 | Concurrency, viva, cleanup | measured latency/queue, conclusions |

Original 15 exercises in STUDENT_LAB_GUIDE.md remain usable. Replace the architecture inspection with v2 diagrams and use this schedule to combine experiments; not every exercise can be performed serially on a slow CPU in 180 minutes. Assign groups of 2–3 and have instructor preflight the reference ECS.

### V2 exercise 1 — MCP tools (10 min)
Objective: distinguish standardized tool invocation from an HTTP API. Select Data Analyst, upload `data/ecs_sample.csv`, submit `Analyze CSV statistics`. Open timeline `mcp_trace`: initialize, notifications/initialized, tools/list, tools/call; inspect tool schema and readOnlyHint. Expected 7 rows, CPU mean 56.1429, max 90. Validate against tool result, not the generated prose. Test direct protocol via `docker compose -p ai-mission-control --profile local exec -T data python -m app.mcp_server` and send JSON-RPC lines from `tests/v2_contract.py` (or run the tests locally). Unsupported `shell` returns an error; no shell is invoked. If MCP error, check logs data and image version. Do not manually alter container permissions.

### V2 exercise 2 — A2A and LangGraph (15 min)
Objective: distinguish agent-to-agent protocol from agent-to-tool MCP. Target Orchestrator; ask `Inspect ECS resources, review error logs and retrieve knowledge about container recovery.` Timeline should show plan, A2A card and message/send, MCP trace, tool results, graph_checkpoint for each visited node and finish. A2A card is fetched from a configured internal hostname, not a model-supplied URL. Validate expected agents cloud/research/devops with the routing score UI. A2A 0.3 synchronous Message subset is implemented; no streaming, remote task lifecycle or cross-organization auth. Graph checkpoints are durable audit snapshots, not resumable LangGraph state; a new task is required after interruption. If selected agents differ from expectations, score the actual plan and document why; don't fabricate a success. `GRAPH_ENGINE=native` is explicit fallback for diagnosis, not the default LangGraph lesson.

### V2 exercise 3 — RAG and document ingestion (20 min)
Objective: compare lexical retrieval vs embedding similarity and grounded generation. In Knowledge ingestion select `data/v2_lab_knowledge.txt`, Index in Qdrant. Expected 1 or more chunks with `DOC-...` IDs. Ask `What is the Aurora service latency objective in the fictional training policy?` in retrieval question; compare Semantic vectors vs Lexical baseline. Lexical baseline searches only built-in knowledge, not uploaded documents; for a fair algorithm comparison use the seed benchmark instead. Select Research Agent, same session ID, submit the question as a mission. Expected retrieved LAB-V2-42 chunk, correct 180 ms p95 and source; verify, not guarantee, model cites retrieved ID. Upload a text-based PDF <=500 KB/15 pages as optional extension. No OCR. If index fails, inspect Qdrant/embedding health; no silent fallback. If retrieval lacks relevant evidence, try clearer question and record failure. Never upload real student data, passwords, confidential logs or untrusted PDFs.

### V2 exercise 4 — AI evaluation (10 min)
Objective: measure retrieval quality and routing accuracy independently of response fluency. Select Lexical baseline, click Evaluate recall@3; repeat Semantic vectors. Five seed questions each have one labeled relevant ID; recall@3 = hits / five. Capture actual scores; semantic may be worse. Select collaboration mission, type `cloud,research,devops` expected IDs, click Score selected mission routing; verify precision, recall, F1 and exact match. A single benchmark does not prove hallucination-free output. Verify CSV arithmetic and manually check whether generated conclusions have evidence. Use Grafana for new MCP, A2A and benchmark gauges.

### V2 exercise 5 — fault, security and load (15 min)
Objective: observe failure boundaries. Stop research with `sudo docker compose -p ai-mission-control --profile local stop research`, submit direct Research, verify failed/retry. Start research, submit again. Then optionally stop qdrant and try semantic retrieval; expect explicit error, not silent lexical fallback; restart qdrant and verify persistence. Request container deletion; denied. Explicit restart approval releases only a manual checklist. Submit three short direct missions and observe queue, CPU and token latency. Do not increase concurrency until baseline measured.

## Advanced features deliberately deferred
Full MCP SDK conformance, resources/prompts/sampling and remote transport, A2A streaming/task lifecycle/auth, true durable LangGraph resume/interrupt, multi-tenant authentication, distributed tracing with OpenTelemetry/Langfuse and automated factuality judging. They are not required to teach the core protocols and would increase resource use and integration risk. Existing Grafana/Prometheus and task-correlated traces are retained and extended. The native graph is an explicit compatible diagnostic option, never silently substituted.

## Official specifications / dependency references
- MCP revision: https://modelcontextprotocol.io/specification/2025-06-18 ; stdio and tools/list, tools/call.
- A2A 0.3: https://a2a-protocol.org/v0.3.0/specification/ ; card and synchronous message/send subset.
- LangGraph StateGraph: https://reference.langchain.com/python/langgraph/graph/state/StateGraph ; package https://pypi.org/project/langgraph/0.6.6/ .
- Qdrant vectors and query: https://qdrant.tech/documentation/concepts/points/ ; https://qdrant.tech/documentation/embeddings/ollama/ .
- Ollama embedding model: https://ollama.com/library/nomic-embed-text:v1.5 ; https://docs.ollama.com/api/embed .
