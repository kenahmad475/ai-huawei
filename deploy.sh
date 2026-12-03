#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "$0")"
if [[ $EUID -ne 0 ]]; then exec sudo -n bash "$PWD/deploy.sh" "$@" || { echo 'Use an ECS root shell (sudo -i), then rerun.' >&2; exit 1; }; fi
source ./common.sh
exec 9>/run/lock/ai-mission-deploy.lock
flock -n 9 || { echo "Another Mission Control deployment is running." >&2; exit 1; }
# Do not inherit an interactive stdin in installation or model probes.
exec </dev/null
umask 077
trap 'echo "Deployment failed near line $LINENO. Run bash status.sh and bash logs.sh; see TROUBLESHOOTING.md." >&2' ERR
[[ -f /etc/os-release ]] || { echo 'Linux required'; exit 1; }
source /etc/os-release
[[ $ID == ubuntu && ( $VERSION_ID == 22.04 || $VERSION_ID == 24.04 ) ]] || { echo 'Supported: Ubuntu 22.04/24.04 LTS'; exit 1; }
case $(uname -m) in x86_64|aarch64) ;; *) echo 'Unsupported architecture'; exit 1;; esac
[[ $(ps -p 1 -o comm=) == systemd ]] || { echo 'systemd host required'; exit 1; }
if [[ ! -f .env ]]; then cp .env.example .env; printf '\nGRAFANA_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 24 2>/dev/null || head -c24 /dev/urandom | od -An -tx1 | tr -d ' \n')" >> .env; fi
chmod 600 .env
if ! grep -q '^GRAFANA_ADMIN_PASSWORD=.' .env; then printf '\nGRAFANA_ADMIN_PASSWORD=%s\n' "$(head -c24 /dev/urandom | od -An -tx1 | tr -d ' \n')" >> .env; fi
# V1 migration: missing options use V2 defaults; explicit values are preserved.
for pair in MODEL_TIMEOUT=240 TASK_TIMEOUT=1800 MODEL_MAX_TOKENS=160 GRAPH_ENGINE=langgraph AGENT_TRANSPORT=a2a EMBED_MODEL=nomic-embed-text:v1.5 EMBED_BASE_URL=http://ollama:11434; do key=${pair%%=*}; grep -q "^$key=" .env || echo "$pair" >> .env; done
provider=$(getenv AI_PROVIDER);
if ! grep -q '^RAG_MODE=' .env; then if [[ $provider == tools ]]; then echo 'RAG_MODE=lexical' >> .env; else echo 'RAG_MODE=semantic' >> .env; fi; fi
rag=$(getenv RAG_MODE); embed=$(getenv EMBED_MODEL);
case $rag in semantic|lexical) ;; *) echo 'RAG_MODE must be semantic or lexical'; exit 1;; esac
 model=$(getenv AI_MODEL); bind=$(getenv BIND_ADDRESS); bind=${bind:-127.0.0.1}
case "$provider" in ollama|openai|tools) ;; *) echo 'AI_PROVIDER must be ollama, openai or tools'; exit 1;; esac
if [[ $provider == openai && -z $(getenv AI_BASE_URL) ]]; then echo 'Set AI_BASE_URL in .env'; exit 1; fi
# No unrestricted/public bind. Private addresses must also have restrictive security groups.
python3 - "$bind" <<'PY'
import sys,ipaddress
try:
 a=ipaddress.ip_address(sys.argv[1]); allowed=a.version==4 and (a.is_loopback or any(a in ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']))
except ValueError: allowed=False
if not allowed: sys.exit('BIND_ADDRESS must be loopback or an explicit RFC1918 private IPv4 address; never 0.0.0.0.')
PY
cores=$(nproc); ram=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo); disk=$(df -Pm / | awk 'NR==2{print $4}'); minram=3500; mincpu=2; mindisk=12000
if [[ $provider == ollama || $rag == semantic ]]; then minram=7000; mincpu=4; mindisk=26000; fi
if docker volume inspect ai-mission-control_models >/dev/null 2>&1 && ( docker image inspect ai-mission-control-app:2.0 >/dev/null 2>&1 || docker image inspect ai-mission-control-app:3.0 >/dev/null 2>&1 ); then mindisk=8000; fi
printf 'Host: %s %s | %s CPUs | %s MiB RAM | %s MiB free root disk\n' "$VERSION_ID" "$(uname -m)" "$cores" "$ram" "$disk"
[[ $cores -ge $mincpu && $ram -ge $minram && $disk -ge $mindisk ]] || { echo 'Insufficient resources; see HUAWEI_CLOUD_DEPLOYMENT.md. For tool-only, explicitly set AI_PROVIDER=tools.'; exit 1; }
if [[ $provider == ollama && $ram -lt 14000 ]]; then echo 'Warning: 8 GiB is minimum; CPU inference and startup can be slow.'; fi
export DEBIAN_FRONTEND=noninteractive
if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
  echo '[1/6] Installing Docker prerequisites'
  apt-get update -q; apt-get install -y ca-certificates curl python3 openssl
  if ! command -v docker >/dev/null; then
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/ai-mission-docker.asc
    chmod a+r /etc/apt/keyrings/ai-mission-docker.asc
    printf 'deb [arch=%s signed-by=/etc/apt/keyrings/ai-mission-docker.asc] https://download.docker.com/linux/ubuntu %s stable\n' "$(dpkg --print-architecture)" "$VERSION_CODENAME" > /etc/apt/sources.list.d/ai-mission-docker.list
    chmod 644 /etc/apt/sources.list.d/ai-mission-docker.list
    apt-get update -q; apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  else
    # Do not remove or replace an existing engine.
    apt-get install -y docker-compose-plugin || { echo 'Existing Docker engine lacks Compose v2; install compatible plugin per Docker docs.'; exit 1; }
  fi
else echo '[1/6] Existing Docker and Compose detected'; fi
command -v curl >/dev/null || { apt-get update -q; apt-get install -y curl; }
systemctl enable --now docker; docker info >/dev/null
if [[ $(getenv GPU_ENABLED) == 1 ]]; then command -v nvidia-smi >/dev/null && nvidia-smi || { echo 'Install NVIDIA driver/container toolkit first'; exit 1; }; fi
# Ensure source mount permissions despite restrictive .env umask.
install -d -m 0755 /var/lib/ai-mission-observe /usr/local/lib/ai-mission-control
install -m 0755 collector.py /usr/local/lib/ai-mission-control/collector.py
cat >/etc/systemd/system/ai-mission-collector.service <<'UNIT'
[Unit]
Description=AI Mission Control scoped host telemetry
After=docker.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/lib/ai-mission-control/collector.py
TimeoutStartSec=60
NoNewPrivileges=true
UNIT
cat >/etc/systemd/system/ai-mission-collector.timer <<'UNIT'
[Unit]
Description=Refresh AI Mission Control telemetry
[Timer]
OnBootSec=10s
OnUnitInactiveSec=15s
Unit=ai-mission-collector.service
[Install]
WantedBy=timers.target
UNIT
chmod 644 /etc/systemd/system/ai-mission-collector.{service,timer}
systemctl daemon-reload; systemctl enable --now ai-mission-collector.timer; systemctl start ai-mission-collector.service
# Use local profile only when starting the local model service; avoid pulling it for external/tool modes.
echo '[2/6] Validating Compose and building application'
compose config --quiet
compose build api
if [[ $provider == ollama || ( $rag == semantic && $(getenv EMBED_BASE_URL) == http://ollama:11434 ) ]]; then
  echo '[3/6] Starting inference service and downloading model (cached on rerun)'
  compose up -d ollama
  for i in $(seq 1 60); do if compose exec -T ollama ollama list >/dev/null 2>&1; then break; fi; sleep 2; done
  compose exec -T ollama ollama list >/dev/null
  ensure_model() {
    if compose exec -T ollama ollama list | awk 'NR>1{print $1}' | grep -Fx "$1" >/dev/null; then
      echo "Cached model: $1"
    else
      timeout 3600 "${D[@]}" compose -p ai-mission-control --profile local exec -T ollama ollama pull "$1"
    fi
  }
  if [[ $rag == semantic && $(getenv EMBED_BASE_URL) == http://ollama:11434 ]]; then ensure_model "$embed"; fi
  if [[ $provider == ollama ]]; then
  ensure_model "$model"
  # Genuine inference smoke test, not a simulated response.
  echo 'Testing genuine local inference (non-interactive HTTP)...'
  compose run --rm --no-deps -T api python -c 'import json,sys,urllib.request; req=urllib.request.Request("http://ollama:11434/api/generate",data=json.dumps({"model":sys.argv[1],"prompt":"Reply with OK only.","stream":False,"options":{"num_predict":8,"num_ctx":2048}}).encode(),headers={"Content-Type":"application/json"}); d=json.load(urllib.request.urlopen(req,timeout=240)); assert d.get("done") and d.get("response","").strip(),d; print("Inference verified:",d["response"])' "$model"
  fi
else
  echo "[3/6] Provider $provider; skipping local inference download"
  compose stop ollama >/dev/null 2>&1 || true
fi
echo '[4/6] Starting API, agents and observability'
compose up -d --no-build api cloud research data devops prometheus grafana qdrant
if [[ $rag == semantic ]]; then
  echo 'Indexing seed knowledge using genuine embeddings and Qdrant'
  for i in $(seq 1 30); do
    if compose exec -T research python -c 'import httpx; httpx.get("http://qdrant:6333/readyz",timeout=2).raise_for_status()' >/dev/null 2>&1; then break; fi; sleep 2
  done
  compose exec -T research python -c 'from app.rag import seed,search; print(seed()); d=search("retrieval augmented generation"); assert d["matches"],d; print("Semantic retrieval smoke test:", [x["id"] for x in d["matches"]])'
fi
echo '[5/6] Checking services'
app_port=$(getenv APP_PORT); app_port=${app_port:-8080}; gp=$(getenv GRAFANA_PORT); gp=${gp:-3000}; pp=$(getenv PROMETHEUS_PORT); pp=${pp:-9090}
for i in $(seq 1 60); do
  if curl -fsS --max-time 3 "http://$bind:$app_port/health" >/dev/null && curl -fsS --max-time 3 "http://127.0.0.1:$gp/api/health" >/dev/null && curl -fsS --max-time 3 "http://127.0.0.1:$pp/-/ready" >/dev/null; then break; fi; sleep 3
done
curl -fsS --max-time 10 "http://$bind:$app_port/health" >/dev/null; curl -fsS --max-time 10 "http://127.0.0.1:$gp/api/health" >/dev/null; curl -fsS --max-time 10 "http://127.0.0.1:$pp/-/ready" >/dev/null
# Probe all four workers and confirm local model visibility.
for i in $(seq 1 20); do
 if curl -fsS --max-time 10 "http://$bind:$app_port/api/overview" | python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if all(d["agents"].values()) and (d["provider"]!="ollama" or d["model_ready"] is True) else 1)'; then break; fi; sleep 3
done
curl -fsS --max-time 10 "http://$bind:$app_port/api/overview" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["version"]=="3.0.0",d; assert all(d["agents"].values()),d; assert d["provider"]!="ollama" or d["model_ready"] is True,d; print("Agent health OK; provider:",d["provider"])'
curl -fsS --max-time 10 "http://$bind:$app_port/api/knowledge/status" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["ready"],d; print("Knowledge ready:",d["mode"])'
systemctl start ai-mission-collector.service
printf '\n[6/6] Deployment ready.\nDashboard: http://%s:%s\nGrafana: http://127.0.0.1:%s/d/mission-control\nPrometheus: http://127.0.0.1:%s\n' "$bind" "$app_port" "$gp" "$pp"
printf 'From your laptop: ssh -N -L %s:%s:%s -L %s:127.0.0.1:%s -L %s:127.0.0.1:%s USER@ECS_EIP\n' "$app_port" "$bind" "$app_port" "$gp" "$gp" "$pp" "$pp"
echo 'V3: MCP stdio, A2A 0.3, graph workflow, RAG and evaluation.'
echo 'Open http://localhost:'"$app_port"'. External provider requires a successful actual task to verify credentials.'
compose ps -a
