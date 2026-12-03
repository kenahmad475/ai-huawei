# V2 assessment (100 marks)
| Criterion | Marks |
|---|---:|
| ECS deployment and private security groups | 10 |
| V1 individual agents, CSV tool accuracy, actual model mode | 15 |
| MCP discovery/call evidence and denied tool | 15 |
| A2A agent card, delegation, LangGraph path and checkpoints | 15 |
| Semantic RAG ingestion, provenance and retrieval comparison | 15 |
| Routing precision/recall/F1 and recall@3 benchmark | 10 |
| Grafana, Prometheus, latency and token evidence | 10 |
| Failure/recovery, approval, concurrency analysis and viva | 10 |

Do not award semantic or LLM marks for tool-only mode. Grade actual evidence, not response fluency. The previous v1 rubric and viva below are retained for reference, not additional marks.

# Assessment rubric (100 marks)

| Criterion | Marks | Full-credit evidence |
|---|---:|---|
| ECS sizing and security | 15 | appropriate resources; restricted rules; SSH tunnel; explain inference needs |
| Deployment and health | 15 | one-command deploy, genuine model-ready and successful model mission; identify services/ports |
| Multi-agent workflow | 20 | model plan, actual delegation/tool calls, evidence, later context, synthesis; identify any routing error |
| Data analysis and RAG | 15 | correct CSV stats and retrieved note IDs; distinguish facts from inference |
| Observability | 15 | task events, tokens where available, latency, Prometheus/Grafana, measured host data |
| Failure and recovery | 10 | stopped worker, retry/failure, alert, restored success; old task remains |
| Security and architecture | 5 | denied request, manual-only approval, no socket or shell, explain limits |
| Concurrency experiment | 5 | measured workload table and reasoned bottleneck analysis |
| Total | 100 | |

Partial credit: 50–75% of criterion for incomplete but correct evidence; zero for absent/fabricated evidence. If tool-only fallback required because lab infrastructure failed, mark genuine inference criterion pending for later actual model demonstration rather than penalizing students for outage; adjust scoring transparently. Do not award full AI-native execution marks for tool-only.

## Viva / sample answers
1. What distinguishes AI-native from conventional microservices? Model influences execution decisions; deterministic services still execute controlled tools.
2. Why not let the LLM execute shell commands? Untrusted output, prompt injection, least privilege; hard allowlists and manual approval.
3. What is inference? Runtime use of trained model weights, not training.
4. What is RAG here? Lexical retrieval of local notes supplied to model; no web/vector retrieval.
5. How do agents communicate? Orchestrator passes prior findings to later specialist in HTTP context.
6. Why SQLite? Simple durable state for single process/ECS; scaling requires robust external persistence.
7. What happens to queued work after API restart? Marked interrupted; manual resubmission.
8. What is a token? Model text unit; reported consumption is provider-dependent.
9. Why is CPU concurrency challenging? Shared inference engine, RAM, queues and limited CPU throughput; measure rather than assume.
10. How is approval enforced? Explicit policy gates; manual checklist only; destructive tools absent.
11. Why separate networks? Reduce reachability and separate observability traffic; not authentication or strict egress.
12. What is MCP? Standard protocol connecting model applications to tools/resources; implemented here via stdio JSON-RPC, not ordinary HTTP tool calls.
13. What is the difference between online and task success? Service HTTP health does not imply model or tool success.
14. What does p95 latency mean? 95th percentile over sampled task histogram; depends on bucket resolution and enough observations.
15. How would you scale? Managed/GPU inference, durable queue, PostgreSQL, authenticated API, external metrics/tracing, evaluate quality and cost.

Suggested reflection: which task decisions should remain deterministic, which can be delegated to models, and what evidence would justify changing the architecture?
