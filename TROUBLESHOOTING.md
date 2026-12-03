# Troubleshooting
Always start in project directory. Root or passwordless sudo required. Do not paste full `.env` or `docker compose config` output into chat/screenshots. Keep security group closed.

| Symptom | Checks | Fix |
|---|---|---|
| SSH timeout | EIP, VPC/subnet, security group TCP22, source IP, key | allow exact source; correct username/key; no public all-ports rule |
| Deploy rejects OS/RAM/disk | `cat /etc/os-release; nproc; free -h; df -h /` | supported Ubuntu LTS; resize ECS/EVS, increase disk; use explicit tool-only only for fallback |
| Docker installation conflict | `docker version; docker compose version; systemctl status docker` | do not uninstall unrelated engine; install matching Compose v2 per official docs or use fresh ECS |
| Image/model pull slow or denied | DNS, outbound, registry access, proxy, disk | region-approved registry mirror, pre-cache reference ECS; retry deploy; no automatic insecure mirror |
| Address already in use | `sudo ss -lntp` | choose unused APP_PORT/GRAFANA_PORT/PROMETHEUS_PORT in `.env` and adjust tunnel; built-in UI monitoring links assume defaults |
| Permission denied `.env` or state | `sudo ls -l .env`; `sudo bash status.sh` | run scripts as root; never chmod 777; state volume owner UID 10001 expected; old pre-existing volume may need controlled ownership repair |
| Ollama model not ready | `sudo docker compose -p ai-mission-control --profile local exec ollama ollama list`; logs.sh ollama | check AI_MODEL exact tag, pull model, run deploy again; CPU slow increase timeout and RAM if justified |
| Model timeout/invalid plan | logs.sh api, events; check CPU/memory; `ollama list` | use short prompt/direct specialist, larger model/GPU, or tune MODEL_TIMEOUT/TASK_TIMEOUT; no silent fake fallback |
| External 503 | endpoint base URL `/v1`, bearer key, model name, regional access, JSON support | correct `.env`, `AI_JSON_MODE=0` only if endpoint rejects JSON mode; rerun deploy; verify actual mission |
| Worker offline | status.sh, logs.sh research | `sudo docker compose -p ai-mission-control --profile local start research`; wait for health; new task |
| Host snapshot missing/stale | `sudo systemctl status ai-mission-collector.timer`; `sudo journalctl -u ai-mission-collector.service -n 30`; `sudo ls -l /var/lib/ai-mission-observe` | `sudo systemctl start ai-mission-collector.service`; verify Docker path and host root permissions |
| Grafana no data | Prometheus /targets, API /metrics; logs.sh prometheus / grafana | wait 10s; verify source provisioning path; tunnel; restart service after config fix |
| Alerts not firing | `mission_agent_up`, /alerts, scrape timestamp | wait configured duration plus scrape/probe; check rules loaded |
| Queue full / 429 | dashboard queue, active metric | wait; limit group requests, don't increase concurrency without measurement |
| CSV 422 | unique headers, proper UTF-8, no variable row widths, nonempty file | correct sample; inspect event error |
| Browser cannot connect | laptop tunnel running? correct EIP? local port conflict? | reopen SSH tunnel in separate terminal; use localhost not EIP:8080 by default |
| Task interrupted after API restart | history status interrupted | submit a new task; no automatic replay |

## Backup and removal
Stop API before copying SQLite state. `sudo docker compose -p ai-mission-control --profile local stop api`; `sudo docker cp $(sudo docker compose -p ai-mission-control --profile local ps -aq api):/state ./mission-state-backup`; then `sudo docker compose -p ai-mission-control --profile local start api`. Backup directory may contain sensitive task excerpts; protect it. `sudo bash remove.sh` removes only named project containers/networks and installed collector, retaining volumes and `.env`. To reclaim all storage, delete dedicated ECS after backups; do not run `docker system prune -a --volumes`. If retaining ECS, list project volumes and explicitly remove only verified intended volumes with instructor approval.

## V2 troubleshooting
- LangGraph import/build error: check pip output and Docker build, run `docker compose -p ai-mission-control --profile local build api`. Do not claim LangGraph works if `GRAPH_ENGINE=native` used as explicit diagnostic fallback.
- Embedding model missing: `docker compose -p ai-mission-control --profile local exec ollama ollama list`, pull `nomic-embed-text:v1.5`; rerun deploy to seed.
- Qdrant not ready: `bash logs.sh qdrant`, verify volume space; rerun deploy. No silent lexical fallback; change method explicitly to compare.
- PDF has no extractable text: use trusted text-based PDF or TXT/MD. No OCR.
- A2A/MCP failures: inspect task error and specialist logs. If A2A compatibility diagnostic needed, set AGENT_TRANSPORT=http and redeploy; MCP remains.
- Actual model timeout: CPU may be slow; use 8–16 vCPU, 16+ GiB, single active mission; increase MODEL_TIMEOUT/TASK_TIMEOUT within realistic bounds in .env if needed.
