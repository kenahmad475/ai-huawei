#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
compose ps -a
systemctl status ai-mission-collector.timer --no-pager || true
