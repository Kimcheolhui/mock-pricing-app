# Copilot SafeRun Instructions

This repository uses Copilot SafeRun for GitHub Copilot/GHCP validation.

When you modify code, do not prepare a PR until you have inspected the diff, selected relevant validation commands, run pre-PR SafeRun validation, reviewed the dynamic output, and confirmed the current workspace state has green SafeRun evidence.

Use these commands from the repository root:

```bash
.github/saferun/bin/ghcp-saferun validate
.github/saferun/bin/ghcp-saferun pre-pr --runner aca --command "<selected validation command>"
.github/saferun/bin/ghcp-saferun status
```

If validation fails, read `.github/saferun/runtime/latest-failure.md`, fix the issue, and run validation again.

Avoid running high-risk generated commands directly on the local machine. Prefer SafeRun validation or sandbox execution for dependency installs, generated scripts, migrations, IaC dry-runs, smoke tests, and PR readiness checks.
