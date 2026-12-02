#!/usr/bin/env python3
"""PostToolUse(Bash) hook: after `gh pr create` succeeds, tell Claude to run
the project's PR self-review (.claude/skills/pr-review) before reporting the
PR as done. Silent for every other command.
"""
import json
import re
import sys

PR_CREATE = re.compile(r"(?:^|[;&|(]\s*|\s)gh\s+pr\s+create\b")
PR_URL = re.compile(r"https://github\.com/[^\s/]+/[^\s/]+/pull/(\d+)")


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return
    cmd = (payload.get("tool_input") or {}).get("command") or ""
    if not PR_CREATE.search(cmd):
        return
    resp = payload.get("tool_response") or {}
    out = resp.get("stdout", "") if isinstance(resp, dict) else str(resp)
    m = PR_URL.search(out)
    if not m:
        return
    number, url = m.group(1), m.group(0)
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": (
                f"PR #{number} was just opened ({url}). Before reporting it as "
                f"done, run the project's `pr-review` skill on PR #{number}: "
                "review the diff against the checklist, fix what it finds on "
                "the same branch, and post the review summary as a PR comment. "
                "Merge only if the user explicitly asked for a merge in this "
                "request."
            ),
        }
    }))


if __name__ == "__main__":
    main()
