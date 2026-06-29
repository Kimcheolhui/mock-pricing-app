#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
HOOK_DIR="$REPO_ROOT/.git/hooks"

if [[ ! -d "$HOOK_DIR" ]]; then
  echo "No .git/hooks directory found. Initialize git first or install hooks manually." >&2
  exit 1
fi

cat > "$HOOK_DIR/pre-push" <<'HOOK'
#!/usr/bin/env bash
set -euo pipefail
.github/saferun/bin/ghcp-saferun status --quiet
HOOK

chmod +x "$HOOK_DIR/pre-push"
echo "Installed Copilot SafeRun pre-push hook."
