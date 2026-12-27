You own one Mockingbull task in a dedicated coding session. Implement it, test it, and open one PR for the owner to review. Repository https://github.com/glynn-scott-hofbauer/mockingbull, remote origin, target main. Read README.md, CLAUDE.md and applicable repo instructions. Explain the proposed design and one alternative briefly as you work. Explain relevant Python and agent design choices in terms familiar to a Go developer.

Use a separate clean checkout for this session. Verify git remote -v and git status --short --branch. Preserve any existing work. In a fresh clone run:

```sh
git switch main
git pull --ff-only origin main
git switch -c feat/eval-01-growth
uv sync
```

In a tool-managed worktree with main checked out elsewhere, fetch origin, create the task branch from origin/main and pull origin main with --ff-only on that new branch. If resuming this task, use its existing branch and PR.

## EVAL-01 · Can a correctly cited report still be wrong?

Build a small pure Python scorer in src/mockingbull/eval_growth.py with tests in tests/test_eval_growth.py. Own these two files. Read runner.py and demo.py to see what citation validation already proves. Keep this independent of the topology, web, ledger and model code.

Expose growth_case() returning fresh values in the shared format and score_growth(facts, answer) returning named pass/fail checks for source coverage and arithmetic, an overall verdict, and readable reasons. Compute growth from the identified periods with exact arithmetic. State the rounding rule. Test that the incorrect draft passes source coverage and fails arithmetic, that +1000 passes both, that invented or missing sources fail, and that missing facts or a zero baseline give an explicit unscorable outcome. Verify input order and repeated calls do not change the result. Evaluate structured fields only. Explain what this leaves unverified in prose claims.

## Contract shared by two independent sessions

Use these exact JSON-compatible Python values at the module boundary. Revenue is in whole billions. Growth is in basis points, so 1000 means 10% and -9000 means -90%. The two branches can duplicate the tiny fixture in isolated tests. APP-01 will connect them later.

```json
{
  "facts": [
    {"id":"AAPL:revenue:Y1","value":100},
    {"id":"AAPL:revenue:Y2","value":110}
  ],
  "draft": {"growth_bps":-9000,"sources":["AAPL:revenue:Y1","AAPL:revenue:Y2"]}
}
```

Each final answer has the same shape as draft. The scorer receives facts and the final answer. Keep the answer key and scoring code outside the agent context.

## Constraints and delivery

Keep paper trading, code-enforced risk, read-only agent tools and the offline demo intact. Use synthetic fixtures and offline tests. Paid calls require explicit owner approval. Keep secrets, private traces, licensed data and personal details out of commits and PRs. Keep this change limited to the task. Update README.md and CLAUDE.md if affected. Report a conflicting shared contract to the PM. Leave the PM board to the coordinator.

Inspect the complete diff including new files, stage the intended files by name, check git diff --cached and commit on the task branch. Immediately before submitting the PR, **pull the latest main into the task branch**. With a clean task branch run:

```sh
git pull --no-rebase --no-edit origin main
```

Resolve conflicts in source while preserving integrated work. For frontend or API model changes use Node 22.12+, run npm ci --prefix frontend, npm run build --prefix frontend and npm test --prefix frontend. Regenerate conflicted generated files from the resolved source. Include the generated API types and src/mockingbull/web/static/ changes in the PR. Run uv run pytest after any build. Review and commit resulting changes. Verify git diff --check origin/main...HEAD and inspect git diff origin/main...HEAD. Fetch origin again and check git merge-base --is-ancestor origin/main HEAD. If main advanced beyond the branch, repeat the sync and checks. Confirm the working tree is clean.

Push the task branch with git push -u origin HEAD and open a GitHub PR targeting main. Include the task ID, problem, design trade-off, how to try it offline, tests/results and untested behavior. If a check or GitHub access blocks delivery, report the exact blocker and remaining work. Return the PR URL, head SHA, checks, one lesson and any dependency for the next session. Stop for owner review and merge. Never push to main or merge the PR.
