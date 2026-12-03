#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "$0")"
if [[ $EUID -ne 0 ]]; then exec sudo -n bash "$PWD/remove.sh" "$@"; fi
source ./common.sh
compose down # no -v; preserve history, metrics, models
systemctl disable --now ai-mission-collector.timer || true
systemctl stop ai-mission-collector.service || true
rm -f /etc/systemd/system/ai-mission-collector.{timer,service} /usr/local/lib/ai-mission-control/collector.py
systemctl daemon-reload
echo 'Removed lab containers/network and collector. Named volumes, snapshot, .env and source remain. No unrelated Docker data removed.'
