# Mockingbull project board

[GitHub repository](https://github.com/glynn-scott-hofbauer/mockingbull) · [Pull requests](https://github.com/glynn-scott-hofbauer/mockingbull/pulls) · Base branch `main`

Use Mockingbull to test an engineering idea quickly. Start each task with one question, exercise it offline, and record what surprised us. A result that rules out an approach is worth keeping.

## Domains

These are areas of responsibility within one application. The owner can rename, split or add domains. Each row has a question that belongs to that domain.

| Domain | Owns | First question |
| --- | --- | --- |
| TOPO · Agent topology | Roles, context boundaries, order, branching and handoffs | Does an independent check catch an analyst's mistake? |
| EVAL · Evaluation | Cases, expected answers, scoring and experiment comparisons | Can we detect false arithmetic with genuine citations? |
| TRACE · Observability | Events, recorded inputs, outputs, history, timing and usage | Can we reconstruct what each agent received? |
| UI · Run explorer | React Flow canvas, inspector, experiment screens and interactions | Can I locate the handoff where an error entered the report? |
| MODEL · Model runtime | Provider adapters, tool loop, validation, limits and cost accounting | What does one more pass cost? |
| DATA · Financial research | SEC filings, prices, retrieval tools and source provenance | Can we retrieve the right figure from the right reporting period? |
| PAPER · Portfolio and risk | Risk checks, ledger, positions and performance | Can an experiment change the paper portfolio? |
| APP · Application services | FastAPI, workspaces, run lifecycle, streaming and integration | Can we compare variants on identical inputs and inspect the results? |

## First experiment

Use made-up revenue of $100 billion in Y1 and $110 billion in Y2. The draft cites both figures and claims a 90% decline. Compare that same draft with and without independent review. Scripted tests establish that the wiring and scorer work. To measure model quality later, add correct drafts, repeated trials and a self-review control with comparable spending.

### First sprint

Task IDs link to the original implementation prompts. Use a separate checkout or tool-managed worktree per session. The coordinator updates the board from each session’s handoff. See the [roadmap proposal](../roadmap-proposal.md) for longer-term ideas.

| ID | Status | Deliverable | Branch | Session / PR |
| --- | --- | --- | --- | --- |
| [EVAL-01](EVAL-01.md) | Merged | Synthetic growth case and deterministic scorer | feat/eval-01-growth | [#7](https://github.com/glynn-scott-hofbauer/mockingbull/pull/7) |
| [TOPO-01](TOPO-01.md) | In review | Two scripted paths with inspectable handoffs | feat/topo-01-review | [#8](https://github.com/glynn-scott-hofbauer/mockingbull/pull/8) |
| [TRACE-01](TRACE-01.md) | Merged | Recorded inputs for existing analyst and executive runs | feat/trace-01-inputs | [#9](https://github.com/glynn-scott-hofbauer/mockingbull/pull/9) |

### Tasks under each domain

| ID | Depends on | Deliverable and acceptance check |
| --- | --- | --- |
| EVAL-02 | APP-01 | Add a correct draft, wrong period and missing evidence. Count harmful changes separately from corrections and show individual failures. |
| TOPO-02 | APP-01 | Add self-review as a control. Record exactly which previous messages each variant sees. |
| TRACE-02 | APP-01 | Retain experiment traces across reloads with stable step and parent IDs. Verify a run can contain the same agent twice. |
| UI-01 | TRACE-01 | Extend the existing agent inspector with run-time assignment, inputs, model, usage and output. Handle old, skipped, scripted and failed runs. |
| UI-02 | APP-01, UI-01 | Add Experiments. Compare two graphs, select nodes and edges, and inspect actual handoffs and Python scores. Label simulated data. |
| MODEL-01 | EVAL-02, TOPO-02 | Add an opt-in model adapter to the experiment. Show model, requests, token usage, time and estimated spend per step. Verify caps with mock HTTP. |
| DATA-01 | EVAL-01 | Create synthetic filing excerpts with similar wording across periods. Test whether adding period filters fixes retrieval errors. |
| PAPER-01 | APP-01 | Verify that approved, rejected and interrupted experiment runs all leave cash, positions and trades unchanged. |
| APP-01 | EVAL-01, TOPO-01, TRACE-01 | Connect the two variants to the scorer through an offline demo API. Return step IDs, handoffs, results and per-check explanations. Keep expected answers out of agent inputs. |
| APP-02 | UI-02, EVAL-02, MODEL-01 | Add repeated comparisons on frozen cases with versioned settings. Report counts, denominators, cost and latency. |

## Coordination

- Assign one ID to one session. Record the model/session, branch and PR here. Move through Ready → In progress → In review → Merged. Use Blocked with a reason when necessary. Confirm merge in GitHub before releasing dependents.
- EVAL-01 and TOPO-01 agree on a small interchange format in their prompts. Each owns its own files. APP-01 owns connecting them. Communicate any proposed format change back to the PM before another session depends on it.
- Merge the first three in any order. After those, land UI-01 then APP-01 then UI-02 for the first comparison. Frontend and API model changes regenerate the same API types and static assets. Give one session at a time responsibility for those outputs, and regenerate after syncing main. Other sessions can work on isolated Python modules concurrently.
- Every implementation session pulls main at the start and again on its task branch immediately before PR submission. Recheck after another relevant merge. Owner reviews and merges via GitHub. Keep PRs small enough to explain in one sitting.
- For a new task, fill in [the session template](session-template.md). For an existing PR, use [the review prompt](review.md). Bring the PR link, test evidence, trade-off and unresolved issue back to this session.

## Learning checkpoint

After each PR, explain the data flow from memory. Which assumption failed? What did the test prove? What would you change if you built this again in Go?
