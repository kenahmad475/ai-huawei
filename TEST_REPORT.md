# V3 quality assurance — 3 December 2026

## Release scope
Built from the actual version 2 ZIP; original project file paths preserved, with new v3 documentation and tests. The user-provided v2 ECS screenshots and logs showed deployment successfully started after the HTTP smoke-test patch, semantic retrieval, MCP/A2A traces and LangGraph checkpoints; they also showed partial missions due to a model read timeout. Those are v2 observations, not evidence that v3 has been deployed.

## Tests actually executed
- 7 original unit tests: PASS.
- 5 v2 protocol/validation tests: PASS, including actual MCP subprocess and mock vector request contracts.
- 5 new v3 tests: PASS, including HTML/JS ID contract, CSV totals, no-CSV tool-mode routing, noninteractive smoke-test defaults, nested vector scope filter shape.
- Multi-process HTTP integration: PASS in tool-only, OpenAI-compatible test double, Ollama test double, using native graph runtime. Tests exercise four real HTTP worker processes, MCP stdio, A2A messaging, CSV validation, audit state, task persistence, session memory, denial, manual approval, error recovery, metrics, routing and lexical evaluation. LLM responses are test doubles only in local tests; default deployment still uses genuine local LLM.
- Shell syntax, Python compilation, Node JavaScript syntax, YAML/JSON parsing: PASS.
- Chromium launched but live navigation to the local API was blocked by environment policy (`ERR_BLOCKED_BY_ADMINISTRATOR`); visual appearance and complete browser interactions were not verified. No screenshot is represented as a real deployment preview.

## Remaining mandatory tests
Docker CLI/daemon and LangGraph package unavailable in this sandbox. Actual Docker Compose config resolution/build, dependency installation, real LangGraph runtime, Qwen/Nomic inference, Qdrant filter behavior and ingestion, monitoring stack, GPU and clean ECS installation require reference ECS acceptance. Docker Compose YAML parsing is not equivalent to `docker compose config`. Existing successful v2 ECS deployment is useful evidence for unchanged dependencies, not a v3 guarantee. No full vulnerability scan, protocol conformance suite or load benchmark. Model tags are not immutable digests and dependencies are not transitively lock-tested.

## Decisions and limitations
- Replaced interactive CLI probe with bounded HTTP `/api/generate`; close stdin for all installation steps; preserve model cache and fixed Compose volumes, no destructive cleanup. Installer uses a lock against parallel deployment.
- 240s model timeout, 1800s mission deadline, 160 output-token cap (96 planning cap) and reduced context; smaller responses are a tradeoff for CPU reliability. Slow hardware or malformed plans can still produce partial/failed tasks. Default task concurrency remains one. No silent simulated fallback.
- Public knowledge operations serialized and blocked when queued/running missions exist, to reduce competition for a shared local model. Knowledge session scope remains unauthenticated; not suitable for personal or confidential documents.
- UI distinguishes selected mission from next mission form, reports live elapsed time and attempted/completed work, filters timeline, renders RAG evidence and evaluation cards, clears stale scenario CSVs and provides sample data. Browser behavior still requires verification.
- MCP and A2A are bounded protocol subsets; LangGraph checkpoints are audit snapshots, not resumable jobs. Queue not durable across service restarts. No unrestricted infrastructure control. Human approval releases a checklist only.
- Raw tool evidence remains available even if interpretation fails. LLM answers and routing are not guaranteed correct.

## Reproduce
```bash
python tests/unit.py
python tests/v2_contract.py
python tests/v3_contract.py
GRAPH_ENGINE=native python tests/integration.py
# Optional on an environment with browser access and Playwright:
BROWSER_TEST=1 python tests/integration.py
# On instructor reference ECS:
bash deploy.sh
bash status.sh
bash verify.sh
```
Follow V3_CLASSROOM_GUIDE.md for further acceptance: verify dashboard navigation, all agents, collaboration, RAG policy, evaluation, Grafana/Prometheus, security and failure/recovery. Test fresh student installation and separate backed-up upgrade. Only distribute after successful reference ECS acceptance. No claim of an error-free deployment on every ECS.
