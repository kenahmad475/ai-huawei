# AI Agent Mission Control
Huawei Cloud HCCDP Solution Architect | 2–3 hour lab | v3.0 | 3 December 2026

A runnable single-ECS, multi-service agentic application. The local Qwen model selects specialists and synthesizes results; the specialists call real, allowlisted tools and interpret evidence. No shell tool, Docker socket mount, public inference port, or cloud credentials are required. This is a shared teaching environment, not a production management plane.

## V3 and retained AI-native features
LangGraph default, MCP stdio tools, A2A 0.3 synchronous agent messages, Qdrant vector RAG, Nomic embeddings, PDF/TXT/MD ingestion, persistent graph audit snapshots and evaluation. Read **V3_CLASSROOM_GUIDE.md** first; **V2_UPGRADE_GUIDE.md** is retained as a historical technical reference. Existing v1 features remain. Run `bash verify.sh` after deployment to test actual model/tool/RAG paths.

## Quick start
Provision Ubuntu 22.04/24.04 LTS, preferably 8 vCPU / 16 GiB RAM / 80 GB EVS, x86-64. 4 vCPU / 8 GiB / 50 GB is the minimum local-model target; performance is not guaranteed. An EIP and outbound internet are needed for first deployment unless using mirrors. Allow inbound TCP 22 only from student/instructor public IPs. Use SSH keys and the default loopback bindings. Never open the monitoring, inference, or agent ports to the internet.

On Windows PowerShell (replace placeholders):
```powershell
scp "$HOME\Downloads\AI_Agent_Mission_Control_v3.zip" ubuntu@ECS_EIP:/home/ubuntu/
ssh ubuntu@ECS_EIP
```
On ECS (use the username appropriate to your image):
```bash
sudo apt-get update && sudo apt-get install -y unzip
unzip AI_Agent_Mission_Control_v3.zip
cd ai-agent-mission-control-v3
bash deploy.sh
```
If noninteractive sudo is not available, use `sudo -i`, then `cd /home/ubuntu/ai-agent-mission-control-v3` and `bash deploy.sh`. Fresh deployment downloads images, Python dependencies and ~1.9 GB chat model + ~274 MB embedding model; Docker images themselves may be several GB. The installer changes host packages and installs a scoped systemd telemetry collector. It does not alter your security group. Use a disposable dedicated ECS.

Open a NEW PowerShell/terminal window on your laptop and leave the tunnel open:
```bash
ssh -N -L 8080:127.0.0.1:8080 -L 3000:127.0.0.1:3000 -L 9090:127.0.0.1:9090 ubuntu@ECS_EIP
```
Browse http://localhost:8080 (application), http://localhost:3000/d/mission-control (Grafana, anonymous viewer), http://localhost:9090 (Prometheus), http://localhost:8080/docs (API). The app will show Ollama ready when the downloaded tag is present. Submit a direct Research task to verify actual LLM output and usage, then an orchestrator task. See DEMO_PROMPTS.md.

## Operations
Run from project directory, as root or with working passwordless sudo. `bash status.sh`, `bash logs.sh [service]`, `bash stop.sh`, `bash restart.sh [service]`, `bash update.sh`, `bash remove.sh`. Removal preserves named volumes; update rebuilds current source with pinned versions, not automatic upstream upgrades. `sudo docker compose -p ai-mission-control --profile local ps -a` lists only lab containers. Never run global Docker prune. No second ECS required.

## Model modes
- Default `AI_PROVIDER=ollama`, `AI_MODEL=qwen2.5:3b-instruct-q4_K_M`, `AI_BASE_URL=http://ollama:11434`. Qwen 3B has its own Qwen license; review model card/terms before use. No external inference charges; ECS/EVS/EIP/bandwidth still cost money.
- External: `cp .env.example .env` before first deploy, then edit `.env` (permissions 600): `AI_PROVIDER=openai`, `AI_BASE_URL=https://YOUR_ENDPOINT/v1`, `AI_MODEL=YOUR_MODEL`, `AI_API_KEY=YOUR_KEY`. API uses bearer auth and `/chat/completions`. Some endpoints need `AI_JSON_MODE=0`; planner must still return strict JSON. ModelArts endpoint paths, API key/IAM requirements, permissions, supported region, model name and billing differ; only compatible bearer-auth endpoints work directly. Don't put keys in prompts, source control or shared screenshots. External sends prompts, retrieved excerpts, statistics/log snippets and prior findings to provider. Do not use real student data.
- Explicit tool-only: set `AI_PROVIDER=tools` and `RAG_MODE=lexical` in `.env` and redeploy. Real deterministic tools, keyword routing, no AI generation and no token counts. Not a substitute for AI-native lesson. Minimum target 2 vCPU/4 GiB/30 GB for this mode or external inference.
- Optional NVIDIA GPU: configure Huawei-supported driver and NVIDIA Container Toolkit on ECS, verify `nvidia-smi`, set `GPU_ENABLED=1` in `.env`, deploy; Compose GPU override is included. Not validated on GPU. Prefer 8 vCPU/16–32 GiB host RAM and 8–16 GiB VRAM for 3B/7B; for 7B set a larger Ollama memory limit and `AI_MODEL=qwen2.5:7b` with adequate disk. GPU availability depends on region/quota.

## Contents
`app/` code; `data/` sample CSV and knowledge corpus; `monitoring/` Prometheus config, alert rules and provisioned Grafana dashboard; `tests/` local HTTP integration and unit tests; `collector.py` host telemetry; `compose.yaml`, GPU override and scripts. All required documentation files are in this directory. No model weights or container images bundled. Read SECURITY.md and TEST_REPORT.md before deploying.

## V3 reliability profile
Fresh `.env` uses MODEL_TIMEOUT=240, TASK_TIMEOUT=1800, MODEL_MAX_TOKENS=160 and TASK_CONCURRENCY=1. Public knowledge operations and missions do not overlap by default. The installer uses a non-interactive HTTP inference test and cached exact model tags. The new dashboard has six workspace views, scenario-specific inputs, evidence cards, timeline filters, progress and selected mission identity. See V3_CLASSROOM_GUIDE.md for migration, student workflow and acceptance checklist. Existing `.env` values are preserved on rerun; update old timeout values explicitly when migrating.
