# Copilot SafeRun Skill

Use this skill when GitHub Copilot/GHCP prepares a PR, validates changes, runs generated code, runs dependency/build/test commands, or inspects a SafeRun failure.

SafeRun is a pre-PR agent sandbox review harness. Before PR creation, the agent must inspect the workspace diff, choose the relevant validation commands, run them through SafeRun in a sandbox, inspect the dynamic output, and only then proceed.

## Procedure

1. Check `.github/saferun/sandbox-validation.yaml`.
2. Inspect the diff and decide which validation commands are relevant for the changed code and tests.
3. Before PR creation, run `.github/saferun/bin/ghcp-saferun pre-pr --runner aca --command "<command>"` for the selected commands. Repeat `--command` for multiple commands.
4. If ACA credentials are unavailable in a local demo, use `--runner local` only as a fallback and clearly state that it is not the real sandbox path.
5. If validation fails, read `.github/saferun/runtime/latest-failure.md` and fix the cause.
6. Repeat sandbox validation until the current workspace state has green evidence.
7. Inspect the dynamic command output and evidence before opening the PR. Do not rely on static policy alone.

## High-risk commands

Do not run high-risk generated commands directly on the local machine unless the user explicitly asks for local execution.

Prefer SafeRun for:

- dependency install commands
- generated shell/Python/Node scripts
- database migrations
- Terraform/Bicep/Helm/Kubernetes dry-runs
- smoke tests and preview validation

## Failure handling

When `.github/saferun/runtime/latest-failure.md` exists, treat it as the source of truth for the next fix. Summarize the failed command, relevant log excerpt, likely cause, and concrete code change before editing.

## PR handling

`ghcp-pr` is an optional fallback wrapper. The preferred MVP path is a GHCP pre-PR hook that requires this skill's sandbox validation procedure before any PR creation action.
