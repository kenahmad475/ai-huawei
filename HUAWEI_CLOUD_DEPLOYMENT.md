# Huawei Cloud deployment

## ECS sizing (engineering estimates, not benchmarks)
| Mode | Minimum target | Preferred |
|---|---|---|
| Local Qwen 3B CPU | 4 vCPU, 8 GiB RAM, 50 GB EVS, 26,000 MiB free (fresh install) | 8 vCPU, 16 GiB, 80 GB EVS |
| Local 7B CPU | 8 vCPU, 16 GiB, 80 GB | 16 vCPU, 32 GiB, 100 GB |
| NVIDIA GPU | 4–8 vCPU, 16 GiB RAM, 8 GiB VRAM, 60 GB | 8–16 vCPU, 32 GiB RAM, 16 GiB VRAM, 100 GB |
| External / tool-only | 2 vCPU, 4 GiB, 30 GB | 4 vCPU, 8 GiB, 50 GB |

Use Ubuntu 22.04 or 24.04 LTS, amd64 preferred; script accepts arm64 but image architecture availability needs verification. CPU inference is variable; prefer 8 vCPU for 2–3 hour class. For a shared ECS, use one small group at a time; 75 simultaneous students are not a suitable target. Allocate one ECS per group or a managed inference service. Do not promise fixed token/s. GPU is optional and requires a Huawei GPU ECS flavor, region availability, drivers and NVIDIA Container Toolkit before deploy.

## Provisioning
1. Console → Elastic Cloud Server → Buy ECS. Select region near classroom, general-purpose compute, Ubuntu public image, VPC/subnet, EVS and key pair. Choose EIP or a VPN/bastion path. Record EIP, private IP, username (image-specific), and key. Budget and delete when finished.
2. VPC → Security Groups → create a lab-only group; remove broad inbound rules. Associate it with ECS.
3. Inbound default: TCP 22 from instructor/student public IP `/32` or actual campus NAT CIDR only. If private direct dashboard is needed, set `BIND_ADDRESS=<ECS private IPv4>` in `.env`, allow TCP 8080 only from trusted private CIDR or trusted campus NAT `/32`; if EIP maps to that NIC, it can still be externally reachable, so restrict rules. Prefer SSH tunnel, which also encrypts traffic. Do not open 3000, 9090, 11434, 8000, 8001. Optional ICMP from trusted sources only. No inbound `0.0.0.0/0`. On existing Docker hosts also review host firewall; Docker published ports may bypass UFW rules.
4. Outbound: allow DNS resolver access, HTTPS 443 and HTTP 80 as required for Ubuntu/Docker/PyPI/Ollama downloads; allow external inference HTTPS only if configured. A default outbound allow rule is convenient in a disposable classroom, but restrict by policy for production. Ensure DNS, time sync and routes/NAT work. Exact domain/IP allowlists depend on registries and region.
5. SSH, SCP, unzip, deploy using README. Verify status and API. ECS CES monitors host resources independently; compare CES to the 15-second local snapshot, remembering sampling differences.

| Host port | Service | Exposure |
|---|---|---|
| 22 | SSH | trusted student/instructor IPs |
| 8080 | app + API | 127.0.0.1 default; tunnel |
| 3000 | Grafana viewer | 127.0.0.1 only |
| 9090 | Prometheus | 127.0.0.1 only |
| none | Ollama 11434, specialist 8001 | Docker network only |

Huawei VPC rules: https://support.huaweicloud.com/eu/usermanual-vpc/en-us_topic_0073379079.html ; ModelArts inference: https://support.huaweicloud.com/intl/en-us/inference-modelarts/inference2.0-modelarts-0002.html ; Docker install: https://docs.docker.com/engine/install/ubuntu/ . Console terminology varies by region.

## V3 preflight
8 vCPU / 16 GiB / 80 GB preferred. In addition to chat model, default deployment pulls Nomic v1.5 (~274 MB) and Qdrant image and indexes seed documents. No inbound 6333/6334. `bash verify.sh` exercises actual deployed services. For low-resource mode explicitly set AI_PROVIDER=tools and RAG_MODE=lexical. Qdrant still starts but semantic mode is disabled; no embedding download in lexical + tool-only. External chat with semantic mode still requires the local embedding model or configured compatible Ollama embed endpoint.
