#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
# Use a fixed project to avoid touching unrelated containers.
if [[ $EUID -eq 0 ]]; then D=(docker); else D=(sudo docker); fi
getenv() { grep -m1 "^$1=" .env | cut -d= -f2- || true; }
compose() { local args=(compose -p ai-mission-control); if [[ -f .env && $(getenv GPU_ENABLED) == 1 ]]; then args+=(-f compose.yaml -f compose.gpu.yaml); fi; "${D[@]}" "${args[@]}" --profile local "$@"; }
