You own one Mockingbull task in a dedicated coding session. Implement it, test it, and open one PR for the owner to review. Repository https://github.com/glynn-scott-hofbauer/mockingbull, remote origin, target main. Read README.md, CLAUDE.md and applicable repo instructions. Explain the proposed design and one alternative briefly as you work. Explain relevant Python and agent design choices in terms familiar to a Go developer.

Use a separate clean checkout for this session. Verify git remote -v and git status --short --branch. Preserve any existing work. In a fresh clone run:

```sh
git switch main
git pull --ff-only origin main
git switch -c feat/topo-01-review
uv sync
```

In a tool-managed worktree with main checked out elsewhere, fetch origin, create the task branch from origin/main and pull origin main with --ff-only on that new branch. If resuming this task, use its existing branch and PR.

## TOPO-01 · What exactly does the reviewer see?

Implement a small offline experiment in src/mockingbull/review_experiment.py and tests/test_review_experiment.py. Own these two files. Study pipeline.py, fake_model.py and events.py. Keep the experiment independent of the main agent registry, scoring module, ledger, API and UI.

Expose run_review(facts, draft, variant) for variants baseline and independent_review. Use the same frozen scripted analyst draft in both. Baseline returns it directly. For independent review, a scripted reviewer first records a calculation using only the facts. A subsequent step sees the calculation and draft and returns a corrected answer if needed. Separate the scripted behavior from the orchestration so tests can inject a mistaken reviewer. Label all outputs scripted and leave model usage unavailable.

Return a JSON-compatible object with variant, steps, final_answer and status. Record stable step IDs, parent IDs, actor, assignment, actual input and output snapshots, and failures. Tests must prove the initial reviewer never sees the draft, the original stays intact, correction and agreement both work, and a failed review ends explicitly. Include a wrong reviewer case to show the orchestrator can pass through a bad result. The scorer will judge it later. Explain why scripted correction alone says nothing about model performance.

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
