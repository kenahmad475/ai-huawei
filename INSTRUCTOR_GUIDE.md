> V2: Follow V2_UPGRADE_GUIDE.md and run `bash verify.sh` on the reference ECS before class. Use pre-cached models.

# Instructor guide
## Before class
- Use dedicated reference ECS 8 vCPU/16 GiB/80 GB, Ubuntu 24.04, private app with SSH tunnel. Validate deploy, actual local inference, Grafana provisioning, Prometheus targets, collector freshness and every demo. Model and images are not included in ZIP. Budget download time and bandwidth; pre-cache model/images on a reference ECS or use an approved golden image with secrets removed. Verify model license and regional access.
- Make student groups of 2–3; provision one ECS per group where budget permits, or stagger tasks on shared reference. A single CPU instance is unsuitable for dozens of concurrent LLM users. Avoid deploying on the production ECS or shared administrative VM. Ensure account quotas and spend limits.
- Review TEST_REPORT.md: local HTTP tests passed with fixture telemetry and mock external model; no Docker, actual Qwen or Huawei VM execution in build environment. Treat first ECS deployment as a required acceptance test, not a guaranteed outcome.

## Teaching sequence
0–15 min: contrast conventional deterministic routing with LLM decision making. Show architecture and security boundaries. Ask students to predict resource bottleneck. 15–45: deploy. Use pre-cached reference if downloads slow. 45–90: individual and multi-agent workflows; inspect raw evidence and routing errors. 90–110: metrics and cost/token discussion. 110–130: deliberately stop research worker, observe retry and alert; restart. Demonstrate denial/manual approval. 130–150: concurrency experiment and viva; buffer to 180 for cleanup.

## Instructor demonstration script
1. Show local model mode and run direct Research. Explain actual inference and token counters. 2. Scenario A/B, show plan and delegation; note 3B model may miss or choose extra agents. 3. CSV sample with exact expected stats. Deliberately ask for unsupported statistic: check whether model hallucinates. 4. Stop/start research; direct task failure versus multi-agent partial results. 5. Delete request denied; explicit restart approval does not execute. 6. Same-session memory and new-session isolation (not security). 7. Compare serial queue and concurrency two; monitor p95, queue, CPU. 8. Show the implemented LangGraph, MCP and vector RAG; discuss ModelArts, Redis and OpenTelemetry as extensions.

## Teaching risks / mitigation
One command hides deployment: require students to trace compose and networks. Weak model can hallucinate: grade evidence not eloquence. CPU slowness: use 8+ vCPU, pre-pull model, short prompts and group submissions. Unauthenticated UI: keep private/tunneled, no real data. Model provider failure: explicitly select tool-only mode for deterministic infrastructure demonstrations; it is not a substitute for genuine AI lab. If ModelArts external endpoint used, verify billing, compatible auth and data policy first. Never present model output as private reasoning or automated remediation.

## Suggested extension lab
Extend LangGraph audit snapshots into resumable checkpoints; use Redis durable queue and PostgreSQL; extend MCP and A2A interoperability, vector retrieval and evaluation dataset; connect managed ModelArts endpoint, IAM-protected CES read-only telemetry, OTel traces, authenticated TLS UI and RBAC; run load tests before horizontal scaling. Do not add all components to today's lesson.
