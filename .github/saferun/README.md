# Copilot SafeRun

Copilot SafeRun validates GitHub Copilot/GHCP-generated changes before PR creation. The MVP centers on a GHCP pre-PR hook contract: the agent inspects the diff, chooses relevant validation commands, runs them in ACA Sandboxes, reviews dynamic output, and records green evidence for the current workspace state.

## Commands

```bash
.github/saferun/bin/ghcp-saferun validate
.github/saferun/bin/ghcp-saferun pre-pr --runner aca --command "<selected validation command>"
.github/saferun/bin/ghcp-saferun status
```

`ghcp-pr` is an optional fallback wrapper. The primary harness surface is `pre-pr`, which is intended to be invoked by a GHCP pre-PR hook before any PR creation action.

For the real ACA Sandbox path, install the ACA runner dependencies in the Python environment used by `ghcp-saferun`:

```bash
python -m pip install -e .github/saferun/cli[aca]
```
