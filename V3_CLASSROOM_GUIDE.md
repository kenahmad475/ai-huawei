# Mission Control v3 — classroom release

## 1. Fresh installation (preferred for students)

Use a dedicated Ubuntu 22.04/24.04 x86-64 ECS. Recommended 8 vCPU / 16 GiB RAM / 80 GB EVS; minimum target 4 vCPU / 8 GiB / 50 GB and at least 26,000 MiB free disk for fresh install. Local CPU inference is slower on small ECS. Keep one mission active; no API key is required. Allow SSH 22 only from trusted source IPs and outbound access to Ubuntu/Docker/PyPI/model registries. All application ports are loopback by default.

Windows PowerShell (replace ECS_EIP and username if needed):
```powershell
scp "$HOME\Downloads\AI_Agent_Mission_Control_v3.zip" root@ECS_EIP:/root/
ssh root@ECS_EIP
```
On ECS, as root:
```bash
apt-get update && apt-get install -y unzip
unzip AI_Agent_Mission_Control_v3.zip
cd ai-agent-mission-control-v3
bash deploy.sh
bash status.sh
bash verify.sh
```
Deployment is noninteractive and prints a real inference smoke test result before starting all services. Model downloads can be slow; they are cached and not repeated when the exact tag exists. If a step fails, correct it and rerun `bash deploy.sh`. Do not prune Docker or delete named volumes. `verify.sh` tests actual inference via direct Data and Research missions, and may take several minutes. Do not start other missions until verification completes. A failed verification is not a successful lab acceptance.

New Windows PowerShell window (keep it open):
```powershell
ssh -N -L 8080:127.0.0.1:8080 -L 3000:127.0.0.1:3000 -L 9090:127.0.0.1:9090 root@ECS_EIP
```
Open http://localhost:8080, http://localhost:3000/d/mission-control, http://localhost:9090, http://localhost:8080/docs. Hard-refresh the app after an upgrade.

## 2. Upgrade existing v2 instructor ECS (not required for students)

Finish running missions. Stop v2 with `bash stop.sh` in its original directory. Back up protected `.env`, code, and named volumes before changing versions; see SECURITY.md. Extract v3 beside v2, never over it. The fixed Compose project `ai-mission-control` retains named volumes, models, history and vector collection. Do not run both versions concurrently. If you have customized provider/ports, copy the existing `.env` securely, then edit `MODEL_TIMEOUT=240`, `TASK_TIMEOUT=1800`, `MODEL_MAX_TOKENS=160` and `TASK_CONCURRENCY=1` (add missing entries; avoid duplicates). Otherwise a new `.env` uses the v3 defaults; to retain existing Grafana credentials copy the old `.env`. Run v3 deploy and verify. Old API history may include earlier partial tasks; those counts are not reset. Rollback using old source/config and preserved backups after stopping v3. The installer does not erase volumes. If using existing student data, remember the shared history and document scope are not access control.

## 3. Dashboard quick tour

- Mission control: live host KPIs, five clickable agent cards, fresh scenarios, CSV sample, explicit target selection, requested action, mission ID/target, workflow progress, event filters, raw tool evidence and model findings. Form target is the *next* mission; the selected mission header is the historical/current mission being displayed. Clicking history loads that specific mission, not a new task. Running/queued counts are distinct. A result marked partial retains available evidence; inspect error details.
- Knowledge & RAG: document ingestion, session scope, fictional sample policy, semantic retrieval cards and raw JSON. Lexical baseline searches the seed corpus only. Use `Ask Research Agent` to populate the form, then launch to demonstrate generation. Uploaded documents are visible to people who know the session ID; use fictional material only.
- AI evaluation: recall@3 benchmark and manually labeled route precision/recall/F1. Select a mission from history first. These measures do not prove answer correctness.
- Infrastructure: scoped host/container telemetry; a running container without a health check is shown as running, not healthy. Grafana/Prometheus links use the default tunnel ports.
- Mission history: search by prompt, session, target or status. Lab guide: in-app learning sequence.

## 4. Suggested 150–180 minute class after provisioning

| Minutes | Activity | Evidence / expected results |
|---|---|---|
| 0–20 | Deployment and architecture | All five agents online; model, graph, transport and RAG mode correct. Verify script may need extra time on CPU; pre-cache instructor ECS. |
| 20–40 | Cloud health + MCP | Click Cloud health then launch; tool_result contains current telemetry. Filter MCP/A2A; inspect tools/list and tools/call. |
| 40–65 | Collaboration | Click Collaboration, launch; expect cloud + devops, but inspect actual plan. A2A card, graph checkpoints, final report or partial evidence. |
| 65–95 | RAG | Finish mission; select Knowledge & RAG, index fictional policy, query `What is Aurora's p95 latency objective?`; retrieve 180 ms, source ID, score. Ask Research Agent; confirm the answer against evidence. |
| 95–110 | Data analyst and memory | Click CSV analysis (built-in seven-row sample), launch. Expected CPU mean 56.1429, max 90, latency max 820, errors sum 30. Repeat with same session and inspect memory event. |
| 110–130 | Evaluation | Evaluate recall@3; compare semantic and lexical seed benchmarks. Select collaboration in history, label `cloud,devops`, score routing. |
| 130–150 | Observability and failure | Grafana + Prometheus, compare model time/tokens and CPU. Stop/restart research as below; observe offline and recovery. |
| 150–165 | Governance | Safety scenario denied; Approval scenario creates manual checklist only. |
| 165–180 | Viva, screenshots, cleanup | Explain AI-native vs microservices, tool evidence, model limitations, cost and isolation. |

Failure experiment (only when no mission is active):
```bash
docker compose -p ai-mission-control --profile local stop research
# observe offline, launch a Research mission, inspect retry/failure
# after failure:
docker compose -p ai-mission-control --profile local start research
bash status.sh
```

## 5. Reliability and troubleshooting

- The observed v2 CLI smoke test stall was replaced by bounded HTTP `/api/generate` with `stream:false` and stdin closed. It must actually return nonempty generated content; no silent tool-only fallback.
- v3 defaults: model timeout 240 s, total mission deadline 1800 s, max generation 160 tokens (structured routing capped at 96), one mission worker. Context passed to specialists and synthesis is bounded more tightly. This trades some answer detail for CPU reliability; timeout changes do not improve hardware speed. A lengthy four-agent mission can still fail or run for several minutes. Use short single-agent tasks first.
- Public indexing/retrieval/evaluation is serialized and refused while missions are active or queued. This prevents common local LLM/embedding contention in a shared teaching instance. Do not submit many missions on one small ECS.
- Direct Data Analyst requires a CSV; scenario buttons clear stale attachments and set the target and action. Actual routing still depends on the LLM and may select a suboptimal plan; v3 rejects plans requiring missing CSV.
- `bash status.sh`, `bash logs.sh api`, `bash logs.sh ollama`, `bash logs.sh research` diagnose service failures. `free -h`, `nproc`, `df -h /`, `docker stats --no-stream` diagnose sizing. On an 8 GiB ECS avoid increasing concurrent inference. Upgrade to 8 vCPU/16 GiB if classroom latency is poor.
- If verify fails with a model timeout, inspect actual logs; retry after all missions are idle. Do not claim success solely because the dashboard loads. If model repeatedly times out, increase compute; smaller model is an explicit alternative with quality tradeoffs. Tool-only mode is only a separately labeled infrastructure exercise.
- If `connection refused`, check deploy output and `bash status.sh` before opening any ports. Keep SSH forwarding; never expose Ollama, Qdrant, specialist APIs or monitoring publicly.
- If `Index in Qdrant` fails, use a small UTF-8 TXT document; scanned PDFs need external OCR. Scope is a classroom convenience, not authentication. Vector search scores are cosine similarity, not confidence or factual accuracy.

## 6. Acceptance gate before sharing

On a clean reference Huawei ECS: deploy, verify, confirm five agents online and all nine services running, complete one collaboration, retrieve and generate using fictional policy, run both evaluation modes, check Grafana/Prometheus, demonstrate denial and manual approval, stop/recover research. Confirm original v2 data remains after a backed-up instructor upgrade. Record actual latency and failure rates; revise class time based on measured performance. Read TEST_REPORT.md for the actual local validation and remaining ECS tests. No software release can be promised error-free on arbitrary cloud hosts.
