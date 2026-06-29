# Fix Latest Copilot SafeRun Failure

Read `.github/saferun/runtime/latest-failure.md`. Identify the failed sandbox command, likely cause, and smallest code/config change needed. Apply the fix, then rerun `.github/saferun/bin/ghcp-saferun pre-pr --runner aca --command "<command>"` with the relevant agent-selected commands.
