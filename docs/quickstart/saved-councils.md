# Saved Councils: How-To

A saved council (called a *tier* in the config file) is a named set of members. Each member is
one AI provider, the model it uses, and an optional effort level. Save a council once, then run
it by name.

You can manage councils two ways. Both edit the same file, `~/.config/llm-council/config.yaml`
(on Windows, `C:\Users\<you>\.config\llm-council\config.yaml`):

- [In the Claude app or Claude Code](#in-the-claude-app-or-claude-code): ask in plain English
  with `/council-setup`.
- [In a terminal](#in-a-terminal): run `council tier ...` yourself.

## Before you start

1. Install the `council` CLI: `pip install the-llm-council`.
2. Check that your providers work: `council doctor`.

On Windows, if `council` is not on PATH, point an alias at it. In PowerShell:

```powershell
Set-Alias council "$env:APPDATA\Python\Python313\Scripts\council.exe"
```

Adjust `Python313` to your Python version. The alias lasts for the current PowerShell session.

## In the Claude app or Claude Code

`/council-setup` is a **slash command**. Type it in the Claude message box, not in PowerShell,
bash or any other shell. A shell will say the term is not recognized.

### Install the plugin

In Claude Code, in the message box:

```
/plugin marketplace add sherifkozman/the-llm-council
/plugin install llm-council@the-llm-council
```

Restart the session if `/council-setup` does not appear when you type `/`. Plugin versions
before the one that added saved councils do not have the command; update the plugin.

Claude runs the `council` CLI for you. It looks for `council` on PATH, then on Windows in
`%APPDATA%\Python\Python3*\Scripts\council.exe`. Install the CLI first.

### Ask for what you want

Type `/council-setup` followed by a request:

| You type | What happens |
|---|---|
| `/council-setup show my councils` | Lists every council with member, model and effort. |
| `/council-setup set codex to gpt-6.1-terra high in complex` | Adds or edits the Codex member of `complex`. |
| `/council-setup change claude in complex to medium effort` | Changes only the effort. |
| `/council-setup remove antigravity-cli from complex` | Removes one member. |
| `/council-setup make general the default` | Sets the council used when a run names none. |
| `/council-setup run complex on review the auth module` | Runs a task with the `complex` council. |

With no request, it shows your councils and asks what to change. It asks instead of guessing
when a provider, model or effort is missing, and confirms before removing a whole council.
After a change it shows the updated list.

## In a terminal

### See your councils

```bash
council tier list          # readable
council tier list --json   # for scripts
```

The default council is marked `(default)`. A member with no effort shows `effort: auto`.

### Add or edit a member

```bash
council tier set NAME PROVIDER --model MODEL --effort EFFORT
```

```bash
council tier set complex claude --model claude-opus-5-5 --effort high
council tier set complex codex --model gpt-6.1-terra --effort high
council tier set general claude --model claude-sonnet-5-5
```

- The council is created if it does not exist.
- To change one thing, pass only `--model` or only `--effort`.
- `--effort auto` removes the saved effort and lets the provider choose.
- A new member needs a `--model`.

### Remove a member or a council

```bash
council tier remove complex antigravity-cli   # one member
council tier remove complex                   # the whole council
```

Removing the default council is refused. Pick another default first.

### Set the default council

```bash
council tier default general
```

A run that names no `--tier`, `--providers` or `--models` uses the default.

### Run a council

```bash
council run drafter --mode arch "Design a rate limiter" --tier complex
council run critic --mode review "Review src/auth.py" --tier general
council run drafter "Draft a changelog"          # uses the default council
```

To take one provider from each council, use `provider=council`:

```bash
council run drafter --mode arch "..." --tier claude=complex,antigravity-cli=general
```

`--tier` cannot be combined with `--providers` or `--models`. A provider can be picked only
once per run.

## Providers, models and effort

- **Providers:** `claude`, `codex` and `antigravity-cli` take an effort. Other providers
  accept a model but no effort.
- **Efforts:** `low`, `medium`, `high`, `xhigh`, `max`. A given model may support fewer.
- **A run-wide reasoning profile wins** over a member's saved effort.
- **Antigravity models:** list them with `agy models`. When you set `--effort`, drop the
  `-low/-medium/-high/-xhigh` suffix from the model ID (use `gemini-4-neon --effort high`, not
  `gemini-4-neon-high`).
- **Antigravity only drafts.** A council that includes it also needs another member for
  critique and synthesis.
- **Codex:** if `~/.config/llm-council/codex-shared-local.json` exists, only the model and
  reasoning pairs listed in that file run. See [the docs index](../index.md) for how to create
  one.

## Editing the file directly

`council tier set` writes the `tiers:` section for you. You can also edit it by hand; see
[`examples/tiers.config.yaml`](../../examples/tiers.config.yaml):

```yaml
tiers:
  complex:
    claude: {model: claude-opus-5-5, effort: high}
    codex: {model: gpt-6.1-terra, effort: high}
  general:
    claude: claude-sonnet-5-5      # a plain model ID means effort: auto
defaults:
  tier: general
```

The model IDs above are examples. Use IDs your accounts offer.

## Troubleshooting

| Problem | Fix |
|---|---|
| `/council-setup : The term '/council-setup' is not recognized` | You typed it in PowerShell. Type it in the Claude message box. |
| `/council-setup` is missing from the `/` menu | Update the `llm-council` plugin and restart the session. |
| `council : The term 'council' is not recognized` | Install the CLI, or set the PowerShell alias shown above. |
| `Unknown council 'x'` | Check the name with `council tier list`. |
| `'codex' is new in 'x'; give it a --model` | A new member needs `--model`. |
| `--tier needs a 'tiers:' section` | You have no saved councils yet. Run `council tier set` first. |
