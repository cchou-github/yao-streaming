#!/usr/bin/env python3
"""SessionStart hook: give every new session the two facts CLAUDE.md says to
check first, without having to remember to check them.

- Open PRs (`gh pr list --state open`) - the most current "what's in flight".
- Whether AWS infra is currently up, read from the local terraform state.
  Infra is meant to be destroyed between sessions, so a non-empty state
  means it's billing right now - surfaced to the user too, not just Claude.

Only counts resources in the state file; never prints any of its values
(the state holds the RDS master password in plaintext).
"""
import json
import os
import subprocess

root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
lines, warning = [], None

try:
    prs = subprocess.run(
        ["gh", "pr", "list", "--state", "open",
         "--json", "number,title,headRefName",
         "--template", "{{range .}}#{{.number}} {{.title}} ({{.headRefName}})\n{{end}}"],
        cwd=root, capture_output=True, text=True, timeout=8,
    )
    if prs.returncode == 0:
        lines.append("Open PRs: " + (prs.stdout.strip().replace("\n", "; ") or "none"))
    else:
        lines.append("Open PRs: unknown (gh failed - check `gh auth status`)")
except Exception:
    lines.append("Open PRs: unknown (gh not available or timed out)")

state_path = os.path.join(root, "terraform", "terraform.tfstate")
try:
    with open(state_path) as f:
        count = len(json.load(f).get("resources") or [])
    if count:
        warning = (f"AWS infra is UP ({count} resource entries in terraform state) - "
                   "it's billing now. Destroy it when you're done.")
        lines.append(warning)
    else:
        lines.append("AWS infra: down (terraform state is empty).")
except FileNotFoundError:
    lines.append("AWS infra: no local terraform state on this machine.")
except Exception:
    lines.append("AWS infra: couldn't read terraform state.")

out = {"hookSpecificOutput": {"hookEventName": "SessionStart",
                              "additionalContext": "\n".join(lines)}}
if warning:
    out["systemMessage"] = warning
print(json.dumps(out))
