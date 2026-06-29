#!/usr/bin/env bash
set -euo pipefail

command_text="${*:-${GHCP_COMMAND:-}}"

if [[ -z "$command_text" ]]; then
  exit 0
fi

case "$command_text" in
  "az deployment group create"*|"terraform apply"*|"kubectl apply"*)
    echo "Blocked by Copilot SafeRun command policy: $command_text" >&2
    exit 2
    ;;
  "npm install"*|"pip install"*|"uv sync"*|"alembic upgrade"*|"prisma migrate"*|"terraform plan"*)
    echo "Copilot SafeRun recommends sandbox execution for: $command_text" >&2
    echo "Run: .github/saferun/bin/ghcp-saferun validate" >&2
    exit 0
    ;;
  *)
    exit 0
    ;;
esac
