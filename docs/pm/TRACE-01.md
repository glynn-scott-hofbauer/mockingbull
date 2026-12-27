You own one Mockingbull task in a dedicated coding session. Implement it, test it, and open one PR for the owner to review. Repository https://github.com/glynn-scott-hofbauer/mockingbull, remote origin, target main. Read README.md, CLAUDE.md and applicable repo instructions. Explain the proposed design and one alternative briefly as you work. Explain relevant Python and agent design choices in terms familiar to a Go developer.

Use a separate clean checkout for this session. Verify git remote -v and git status --short --branch. Preserve any existing work. In a fresh clone run:

```sh
git switch main
git pull --ff-only origin main
git switch -c feat/trace-01-inputs
uv sync
```

In a tool-managed worktree with main checked out elsewhere, fetch origin, create the task branch from origin/main and pull origin main with --ff-only on that new branch. If resuming this task, use its existing branch and PR.

## TRACE-01 · What did each agent actually receive?

Make the existing run inspector's data source capable of showing the assignment, model and exact initial application input for each invoked agent. Start in runner.py, events.py, records.py and recorder.py under src/mockingbull. Add focused tests in tests/test_recorder.py and related tests if necessary. This task owns the API model and generated web artifacts. UI work follows in a separate PR.

Capture a snapshot at invocation using the same serialized application input passed to model.run. Record the agent instructions and configured model identifier when available. Existing runs use a single configured model and already record tool reads, usage and outputs. Reuse that information. Document the distinction between application input and provider-specific messages. Keep secrets, HTTP headers, hidden reasoning and environment values out of the record.

Test analyst and executive inputs, including reports and pre-trade portfolio, old saved records missing the new fields, failed/skipped agents and demo mode with no billed model. Verify round-trip persistence and run detail API behavior. Keep summary payloads small. Preserve existing trading behavior. Report the exact fields and null semantics to UI-01. Rebuild generated types and web assets before testing.

## Constraints and delivery

Keep paper trading, code-enforced risk, read-only agent tools and the offline demo intact. Use synthetic fixtures and offline tests. Paid calls require explicit owner approval. Keep secrets, private traces, licensed data and personal details out of commits and PRs. Keep this change limited to the task. Update README.md and CLAUDE.md if affected. Report a conflicting shared contract to the PM. Leave the PM board to the coordinator.

Inspect the complete diff including new files, stage the intended files by name, check git diff --cached and commit on the task branch. Immediately before submitting the PR, **pull the latest main into the task branch**. With a clean task branch run:

```sh
git pull --no-rebase --no-edit origin main
```

Resolve conflicts in source while preserving integrated work. For frontend or API model changes use Node 22.12+, run npm ci --prefix frontend, npm run build --prefix frontend and npm test --prefix frontend. Regenerate conflicted generated files from the resolved source. Include the generated API types and src/mockingbull/web/static/ changes in the PR. Run uv run pytest after any build. Review and commit resulting changes. Verify git diff --check origin/main...HEAD and inspect git diff origin/main...HEAD. Fetch origin again and check git merge-base --is-ancestor origin/main HEAD. If main advanced beyond the branch, repeat the sync and checks. Confirm the working tree is clean.

Push the task branch with git push -u origin HEAD and open a GitHub PR targeting main. Include the task ID, problem, design trade-off, how to try it offline, tests/results and untested behavior. If a check or GitHub access blocks delivery, report the exact blocker and remaining work. Return the PR URL, head SHA, checks, one lesson and any dependency for the next session. Stop for owner review and merge. Never push to main or merge the PR.
