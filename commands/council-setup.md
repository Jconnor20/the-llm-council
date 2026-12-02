---
name: council-setup
description: List, add, edit, remove or run saved LLM councils (which AI, model and effort)
argument-hint: "e.g. show my councils | set codex to gpt-6.1-terra high in complex | run complex on <task>"
---

Manage the user's saved councils with the `council` CLI. Request: $ARGUMENTS

Find the executable: `council` on PATH, else on Windows
`%APPDATA%\Python\Python3*\Scripts\council.exe`. Never edit the config file by hand.

| Goal | Command |
|---|---|
| Show | `council tier list --json` |
| Add or edit a member | `council tier set NAME PROVIDER --model MODEL --effort EFFORT` |
| Change only one thing | pass just `--model` or just `--effort` |
| Let the provider choose effort | `--effort auto` |
| Remove a member / council | `council tier remove NAME [PROVIDER]` |
| Set the default council | `council tier default NAME` |
| Run | `council run SUBAGENT "TASK" --tier NAME` (omit `--tier` for the default) |

- Providers: `claude`, `codex`, `antigravity-cli` (others accept a model but no effort).
- Efforts: low, medium, high, xhigh, max. A model may support fewer.
- Antigravity models: run `agy models`. Drop the `-low/-medium/-high/-xhigh` suffix when
  setting an effort (`gemini-4-neon` with `--effort high`).
- Codex models: on a machine with `~/.config/llm-council/codex-shared-local.json`, only the
  model and reasoning pairs listed in that file run.
- Antigravity only drafts, so a council also needs another member for critique and synthesis.

If the request is empty, show the councils and ask what to change. If a provider, model or
effort is missing, ask rather than guess. Confirm before removing a whole council.
Afterwards show `council tier list`.
