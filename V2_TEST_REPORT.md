# V2 quality assurance — 3 December 2026

## Status: source package built; ECS acceptance still required
This package starts from all 45 files of v1. The original v1 ZIP remains unchanged. V2 adds MCP, A2A, graph orchestration, vector retrieval/ingestion and evaluation while preserving the original UI, five agents, provider interface, scoped telemetry, monitoring, scripts and sample data. This report supersedes the v1 test report. No claim of successful Huawei Cloud deployment is made.

## Tests actually executed in build environment
| Check | Result |
|---|---|
| Original 7 unit tests (CSV, retrieval, plan, allowlist, sample data) | PASS |
| 5 additional V2 tests | PASS: real MCP stdio JSON-RPC handshake, discovery/call, forbidden tool; vector request contract with test doubles; text extraction and blank PDF rejection; invalid vector rejection; explicit lexical fallback behavior |
| Multi-process HTTP integration, tool-only | PASS: four actual specialist processes, A2A card/message, actual MCP subprocesses, native graph, graph audit checkpoints, CSV, history, memory, approvals, denied deletion, origin guard, agent stop/retry/restart, metrics, lexical retrieval and evaluation |
| Multi-process HTTP integration, OpenAI-compatible and Ollama modes | PASS with local test-double chat API; same regression cases and reported tokens; **not real LLM inference** |
| Routing F1/exact-match and five seed lexical benchmark cases | PASS in HTTP integration |
| Python compile, shell and JS syntax, YAML/JSON parsing, ZIP integrity | PASS (see package manifest) |
| Dependency declarations and official specs | Reviewed; top-level and core LangGraph companion versions pinned; transitive dependency closure not lock-tested |

## Not run / mandatory ECS acceptance
The build environment has no Docker daemon, no real Ollama/Qdrant services, and could not download LangGraph from PyPI. Therefore Docker Compose runtime/build and image pulls, real LangGraph graph execution, model download/actual Qwen inference, real embedding quality, Qdrant persistence and query behavior, actual PDF text extraction on uploaded documents, browser interaction, GPU mode, Grafana/Prometheus live integration and end-to-end Huawei ECS deployment are **not verified**. The vector request contract test uses fake vectors only in tests; production code calls real /api/embed and Qdrant. No full vulnerability scan, interoperability conformance suite or load benchmark performed. `GRAPH_ENGINE=native` was explicitly set only for local integration runs; default on ECS is LangGraph. Dependency resolver and import are checked during Docker build via pip check and import. Versions are tags, not immutable digests; transitives not all locked. Preflight instructor reference ECS is mandatory. If graph install fails, native engine is an explicit diagnostic mode, not evidence of LangGraph working.

## Run tests
From extracted folder in a Python 3.13 environment with requirements installed:
```
python tests/unit.py
python tests/v2_contract.py
GRAPH_ENGINE=native python tests/integration.py
GRAPH_ENGINE=langgraph python tests/integration.py
```
On ECS after `bash deploy.sh`, run `bash verify.sh`: actual semantic retrieval, direct Data and Research missions, graph audit steps, MCP, A2A and model call events. Run V2_UPGRADE_GUIDE exercises for collaboration, document ingestion, retrieval benchmark and failure recovery. Test Grafana and Prometheus via tunnel. Record real results; do not equate health checks with successful inference.

## Acceptance matrix
| Requirement | Status |
|---|---|
| Original five agents, real tools, queue, memory, history, policy, monitoring, CSV | Preserved, regression tested in local HTTP/native graph path |
| Genuine MCP protocol | Implemented 2025-06-18 stdio tools subset, tested internally; not full SDK conformance |
| A2A | Implemented 0.3 synchronous Message subset, HTTP integration passed; not full task lifecycle/streaming/auth |
| LangGraph | Implemented and default; API inspected, package unavailable locally, ECS verification mandatory |
| Durable graph snapshots | Implemented and locally tested; audit-only, not resumable checkpoint state |
| Semantic RAG + PDF/TXT/MD | Implemented using real Nomic/Qdrant interfaces; mock request tests and text extraction pass; real vector service and PDF positive extraction not tested |
| Evaluation | Five labeled seed questions; recall@3, route precision/recall/F1, deterministic CSV checks; no automated factuality judge |
| Advanced observability | V1 metrics + MCP/A2A and recall counters, persistent task timeline; OpenTelemetry/Langfuse deferred |
| Security | No arbitrary shell or Docker socket, manual approval only, no public internal ports; shared unauthenticated classroom service, not production |
| Deployment | Single script design; external downloads needed, actual Docker/ECS run pending |

## Risks and mitigations
CPU models can be slow, especially alternating embedding/chat loads. Pre-cache both models and use 8 vCPU/16 GiB or more. Small models can misroute or hallucinate; compare evidence and evaluation. Uploaded content is untrusted; use only instructor-approved examples. Session scope is not authorization. Qdrant data and audit history persist; backup before upgrading. The in-memory queue does not survive restarts. Model output cannot execute commands. No claim of full production security or protocol compatibility. See V2_UPGRADE_GUIDE and SECURITY.
