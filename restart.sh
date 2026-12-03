#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
if [[ $# -gt 0 ]]; then compose restart "$@"; else bash deploy.sh; fi
