# Validate With Copilot SafeRun

Inspect the current diff, choose the relevant test/build/lint/smoke commands, and run `.github/saferun/bin/ghcp-saferun pre-pr --runner aca --command "<command>"` from the repository root. Repeat `--command` for multiple commands. If it fails, read `.github/saferun/runtime/latest-failure.md`, fix the issue, and rerun pre-PR validation.
