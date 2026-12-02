---
name: pr-review
description: Self-review a pull request in this repo before calling it done - read the diff, run the checks that apply to what changed (Terraform, app, Lambda, k8s, docs), fix problems on the same branch, and post the review summary as a PR comment. Use right after opening a PR (a hook reminds you), or when asked to review a PR.
---

# PR self-review

Runs after every `gh pr create` (the `after_pr_create.py` hook injects a reminder). The goal is that nothing reaches `main` without someone having actually checked it — and since the author and reviewer are usually both Claude, the checks below are concrete on purpose.

## 1. Read what changed

```
gh pr view <N>
gh pr diff <N> --name-only
gh pr diff <N>
```

For non-trivial code changes, also run the built-in `code-review` skill against the PR for a correctness pass. Docs-only or one-line config changes don't need it.

## 2. Run the checks for each area the diff touches

| Area | Checks |
|---|---|
| `terraform/` | `terraform fmt -check -recursive` and `terraform validate` (run `terraform init` first if needed). If resources, versions or variables changed, run `terraform plan` and quote the `Plan:` line. **Never** `apply`/`destroy` as part of a review. Check any version or capability claim against real AWS or provider docs (`aws ... describe-*`, provider source), not memory. New non-obvious choices need a *why* comment, like the rest of `terraform/`. |
| `app/` | `docker compose exec app ./gradlew test` if the compose stack is up. If it's down, say the tests weren't run — don't imply they passed. Flyway: never edit an applied `V<n>__*.sql`, add a new one. |
| `lambda/` | `cd lambda && ./gradlew test shadowJar`. Note in the PR that the jar must be rebuilt before the next `terraform apply`. |
| `k8s/aws/` | Only `app.yaml.template` is committed (`app.yaml` is generated). `deploy.sh` must stay idempotent and keep reading live values from `terraform output`. |
| Docs, `CLAUDE.md`, `.claude/skills/` | Grep for every name, command, number or path the PR changed, and fix stale copies elsewhere (`docs/guide/`, `README.md`, `CLAUDE.md` "Current status", skills, SQL/script header comments). |
| `.claude/hooks/`, `.claude/settings.json` | Pipe-test each changed hook with a synthetic payload (`echo '{"tool_input":{"command":"..."},"cwd":"'$PWD'"}' \| python3 .claude/hooks/<hook>.py`) for both a case that should trigger and one that shouldn't. |

Always, whatever changed:

- **No secrets or live values in the diff**: no `*.tfstate*`, `*.tfplan`, real `*.tfvars`, `k8s/aws/app.yaml`, passwords, keys or tokens.
- **The PR body is true.** Every checked box in "Test plan" must have actually been run against *this* diff — re-run anything that was checked against an earlier version of the change. Unchecked boxes are fine; false checks are not.
- **Size**: one concern per PR. If the diff mixes unrelated changes, split it.

## 3. Fix, then re-check

Push fixes as new commits on the same branch, update the PR body if the scope or test plan changed, and re-run the affected checks.

## 4. Post the review

GitHub doesn't allow approving your own PR, so post the result as a comment:

```
gh pr comment <N> --body "Self-review: <LGTM | issues found and fixed | blocking issues>
- <each check run, with its actual result>
- <anything not checked, and why>"
```

## 5. Merge only when asked

Merge only if the user explicitly asked for a merge in this request ("merge it if it looks fine" counts; an earlier approval for a different PR doesn't):

```
gh pr merge <N> --merge --delete-branch
git checkout main && git pull --ff-only
```

Otherwise report the review result and ask whether to merge.
