#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
echo 'Rebuild/redeploy current source and pinned dependencies; persistent volumes preserved. Back up first.'
bash deploy.sh
