# Student practical: AI Agent Mission Control
**For version 3, follow V3_CLASSROOM_GUIDE.md for the redesigned dashboard and practical sequence, alongside these foundational exercises.** Duration: 150–180 minutes. Work in groups of 2–3. Record screenshots and actual results. Instructor should pre-provision or pre-cache one reference ECS before class. Internet/model downloads and CPU inference can exceed the time budget; use reference ECS for discussion if setup takes too long. All commands run on ECS unless marked laptop. Keep all services private.

| Time (min) | Activity | Evidence |
|---|---|---|
| 0–15 | Concepts, provision ECS, security group | sizing and rule screenshot |
| 15–45 | SCP, unzip, one-command deploy | healthy services, UI, model mode |
| 45–65 | inspect architecture and individual agents | diagram and real tool results |
| 65–90 | multi-agent mission and CSV | plan, handoffs, statistics |
| 90–110 | monitoring and metrics | Grafana, Prometheus |
| 110–130 | failure/recovery and approval | offline, retry, alert, recovery |
| 130–150 | concurrency and compare | measurements, viva |
| 150–180 | buffer/cleanup | submission |

## 1. Provision ECS (10 min)
Objective: choose compute for inference rather than only web traffic. Follow HUAWEI_CLOUD_DEPLOYMENT.md; use Ubuntu 22.04/24.04, 8 vCPU/16 GiB/80 GB recommended, EIP and SSH key. Run `nproc; free -h; df -h /`. Expected: resources meet minimum; capture output. Validation: explain why RAM and CPU matter for model weights and inference. Troubleshooting: region quota, flavor capacity, key pair, billing, EVS capacity; ask instructor for reference instance if unavailable.

## 2. Security group (5 min)
Objective: least-privilege networking. Allow TCP 22 from actual trusted source only. Use SSH tunnels for 8080, 3000, 9090; never expose 11434/8001/6333/6334. Expected: only SSH accessible from allowed laptop. Validation: SSH succeeds; check console rules, not just UFW. Troubleshooting: check campus public NAT IP, EIP, subnet route, username and key. Do not open all ports to troubleshoot.

## 3. Transfer package (5 min)
Objective: deploy reproducibly. Laptop PowerShell: `scp "$HOME\Downloads\AI_Agent_Mission_Control_v3.zip" ubuntu@ECS_EIP:/home/ubuntu/`. ECS: `sudo apt-get update && sudo apt-get install -y unzip`, `unzip AI_Agent_Mission_Control_v3.zip`, `cd ai-agent-mission-control-v3`, `ls -la`. Expected: deploy.sh, compose.yaml, app, monitoring, docs. Validation: ZIP extracted successfully and README visible. Troubleshooting: substitute correct username/path, use `scp -i path-to-key`, check `pwd` and space.

## 4. Deploy (20–30 min active/setup buffer)
Objective: automate repeatable install. `bash deploy.sh`; root shell if sudo requires interactive password. Follow printed URLs and tunnel from README in separate laptop terminal. Expected: local model download, inference smoke response, all four workers healthy, web interface. Validate `sudo bash status.sh` and dashboard mode `ollama`, model ready. Submit Research task; verify LLM usage events. Troubleshoot: read TROUBLESHOOTING.md; do not silently switch to tool-only and claim AI inference. If slow, use pre-cached reference ECS.

## 5. Examine architecture (5 min)
Objective: differentiate data plane, control plane and inference. Read ARCHITECTURE.md, inspect `compose.yaml`, `app/core.py` and `app/main.py`; identify exposed vs internal ports, three networks and named volumes. Expected: diagram mapping orchestrator, four workers, Ollama, SQLite and observability. Validate: explain why no Docker socket is in workers. Troubleshoot: `sudo docker compose -p ai-mission-control --profile local config --services` (do not screenshot full config because it may reveal secrets).

## 6. Individual agent (10 min)
Objective: separate tool measurement from model synthesis. Select Research, prompt `Explain RAG and agent orchestration using local knowledge`. Select DevOps with `Inspect logs for errors`. Expected: actual retrieved note IDs/log evidence and interpretation; tokens if provider reports. Validate: open tool result and compare finding with evidence. Troubleshoot: model not ready, selected agent offline, no relevant retrieval; empty evidence is not a fabricated result.

## 7. Multi-agent collaboration (15 min)
Objective: observe model-driven routing, context and handoffs. Use Scenario B in DEMO_PROMPTS.md with your session. Expected: plan of relevant agents; each tool call, result and message; final synthesis. Validate: identify first delegation, later previous-agent context and number of tool calls. If small model misses an agent, record the routing error and try clearer prompt/direct agent; do not edit evidence. Troubleshooting: malformed plan retries, deadline, CPU saturation.

## 8. CSV data analysis (10 min)
Objective: deterministic statistics vs model interpretation. Upload `data/ecs_sample.csv` from your extracted local ZIP (download/extract locally if needed). Select Data Analyst; ask for high CPU and latency patterns. Expected: 7 rows; CPU mean 56.1429, max 90; latency max 820; errors max 12. Validate in raw evidence; check model does not fabricate correlation coefficient (tool does not compute correlation). Try invalid row widths and observe failed validation. Troubleshoot: UTF-8, comma-delimited unique headers, 200KB/2000 row limit.

## 9. Cloud infrastructure (5 min)
Objective: live telemetry. Select Cloud Infrastructure, prompt `Inspect ECS CPU, RAM, disk, container health`. Compare output with `free -h`, `df -h /`, `sudo bash status.sh`; compare CES if enabled. Expected: actual host snapshot, timestamp, container states. Validate age under 90s; acknowledge different sampling. Troubleshoot `sudo systemctl status ai-mission-collector.timer`, `sudo journalctl -u ai-mission-collector.service -n 20`.

## 10. Observe execution (5 min)
Objective: distinguish planning summary, tool evidence and output. Launch a new mission; watch queued/running/finished, agent flow, timeline, usage and elapsed time. Same session run another task; check memory event. Expected: events appear via polling approximately every 2.5 seconds; not private model reasoning. Validate: record model mode, tokens where supported, and task status. Troubleshoot refresh UI and inspect `/api/tasks/{id}`.

## 11. Grafana and Prometheus (10 min)
Objective: correlate task behavior with infrastructure. Open tunneled http://localhost:3000/d/mission-control and http://localhost:9090/targets; check target UP. In Prometheus query `mission_agent_up`, `mission_tasks_total`, `mission_host_cpu_percent`, `mission_tokens_total`, `mission_queue_size`. Expected: time-series and counters (histogram p95 needs enough samples). Validate: compare counters before and after mission, note scrape interval. Troubleshoot: tunnel mapping, Grafana data source URL, API /metrics, wait for scrape. Alerts page shows pending/firing after configured duration; no Alertmanager notifications.

## 12. Stop an agent (8 min)
Objective: observe fault isolation. Instructor runs `sudo docker compose -p ai-mission-control --profile local stop research`. Expected: agent offline in dashboard; Prometheus AgentOffline pending/firing after ~15–30s plus probe/scrape. Submit direct Research mission; expect failed status, connection retry, no fabricated answer. Other agents remain available. Validate: run direct Cloud task; capture events and alert. Troubleshoot: allow collector/probe delays; verify status with Docker CLI. Never stop Ollama/API during this exercise.

## 13. Restart and verify (5 min)
Objective: recovery. Instructor runs `sudo docker compose -p ai-mission-control --profile local start research`. Expected: online, health restored, alert resolves, new Research mission succeeds. Validate: old failed mission remains in history; new mission has new ID. Troubleshoot logs.sh research and health status. Manually stopped containers require explicit start; restart policy does not automatically undo a manual stop.

## 14. Compare conventional and AI-native (7 min)
Objective: architecture reasoning. Compare deterministic microservices routing against LLM-generated allowlisted plan. Submit destructive request and explicit restart approval scenario from DEMO_PROMPTS.md. Expected: deletion denied; approval releases checklist only. Validate: no shell tool or actual container changes. Explain variability, hallucination, tool policy, RAG and memory. Troubleshoot: regex may overblock or miss language; hard allowlist is actual boundary. No production claims.

## 15. Concurrency/resource experiment (10 min)
Objective: measure inference bottlenecks. Record idle CPU/RAM. Submit 3 Research missions quickly; observe queue and completion latency. Record task latency, model usage, CPU and RAM. Optionally instructor edits TASK_CONCURRENCY=2 and redeploys, repeats with same prompts, then restores 1. Expected: queued tasks, inference serialization/contention; no promised speedup. Validate table below; compare measured end-to-end and model call latency. Troubleshoot 429 queue full (wait), task deadline, insufficient memory; don't increase concurrency blindly.

| Run | Concurrency | Peak CPU % | Peak RAM % | Task 1 s | Task 2 s | Task 3 s | Failures |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 1 | | | | | | |
| B | 2 | | | | | | |

## Submission and cleanup
Submit screenshots of security rules, mode/readiness, multi-agent plan, real tool results, Grafana and failure/recovery; measured table and 150-word architecture reflection. Use `sudo bash remove.sh` to remove lab services while preserving data. Delete disposable ECS/EVS/EIP via console after instructor confirms evidence and backups; avoid ongoing costs. No global prune. Assessment in ASSESSMENT.md.
