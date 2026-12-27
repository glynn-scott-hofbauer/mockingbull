# Mockingbull · Proposed roadmap after the MVP

**Build a paper investment desk where you can put an AI team to the test.**

See the [project board](pm/README.md) for current experiments and PRs.

Start with one user who writes agents and wants to know which ones earn a place on the team. Use Apple and end-of-day data. Keep real money out of scope.

## The experience to build toward

You open the app after the close. The desk recommends buying Apple. The company analyst cites rising revenue. You notice that margins fell in the same filing.

You click **Challenge this decision**. A skeptical analyst gets the same evidence and looks for the strongest case against the recommendation. The executive reviews both reports and decides to wait. You see the two decisions side by side, open the margin figures, and see what the extra review cost. The original paper trade is untouched.

You mark the challenge useful because it caught a material omission. A month later, you can also see what buying versus waiting would have meant for the portfolio. Those are two separate judgments. The example uses invented data.

## Why this direction

- A day trading product puts intraday feeds, market hours, order simulation and execution quality first. Choose that path if market mechanics are what you most want to learn.
- A general agent harness puts other developers first. Before designing a framework, find out which capabilities you actually reuse across experiments.
- A paper investment desk gives the harness a demanding first user. Every extra agent has to justify its cost, every claim has a source to inspect, and every decision leaves a record you can revisit.

## Release 1 · Challenge one decision

**Question** Can I see what a second opinion changes?

1. Add one offline story with conflicting evidence. Start from an approved Apple purchase. Offer **Challenge this decision** only for that story.
2. Save the original reports, evidence, quotes, cash, positions, applicable limits and decision time. Record agent instructions or version identifiers, model settings and tool versions. Older runs without the needed inputs remain viewable.
3. Run a scripted skeptic against the saved evidence, then give the executive the original reports plus the critique. Keep executive instructions fixed. Use the existing validation rules. Evaluate any alternative proposal with the same risk rules against frozen state, including prior trades needed by those rules. Give this path no ability to write trades.
4. Show the original and alternative on the decision page. Highlight the changed action, cited evidence, risk result and added calls. Show scripted usage as simulated. Keep the alternative attached to the original run.

**Ship when** a fresh install can demonstrate buy versus wait without keys. Test agreement, invalid citations, a blocked alternative and a failed challenge. An offline challenge must make zero network calls and leave the original run, cash, positions and trade count unchanged.

**Engineering lesson** Separate deciding from executing. The pipeline currently calls the ledger after a proposal. The executive’s recorded input includes the pre-trade portfolio. Check which additional risk inputs a replay needs, such as the number of trades already made that day.

## Release 2 · Find out whether the skeptic helps

**Question** Would I keep paying for this extra agent?

- Build a small fixed set of synthetic cases. Include stale prices, contradictory figures, missing evidence and a sound recommendation the skeptic should leave alone. Write expected checks before running the teams. Reserve unseen cases for later.
- Compare the existing team, a second executive pass without a skeptic, and the skeptic-assisted team. The second pass tests whether simply asking twice gives the same benefit. Hold inputs, model and executive instructions constant. Repeat paid trials only with explicit approval and a hard budget.
- Show failures, missed contradictions, unnecessary reversals, latency and cost with counts and denominators. Manually review whether cited facts actually support a claim. A valid source ID alone cannot tell you that.
- Add **Experiments** with a drill-down from each result to the evidence. Distinguish opening a saved trace from making a new model call. Identical inputs do not guarantee identical model output.

**Ship when** you can change a prompt, run the suite offline, and point to exactly which cases improved or regressed. Keep a paid skeptic optional until its benefit over a second pass is worth the extra cost.

## Release 3 · Give the desk a memory

**Question** Was the original thesis borne out?

- Save a thesis, the evidence that would invalidate it and a review date. Surface due reviews on the overview page.
- Start with prospective comparisons. Freeze both choices before outcomes are known. For a simple first comparison, simulate each action once at the next available session's close, then hold for 20 trading sessions. Compare with leaving the original portfolio alone. State assumptions about fees and corporate actions. Mark incomplete data as pending or unavailable.
- Keep simulated outcomes separate from existing ledger fills. Show process quality alongside outcomes. A lucky gain does not repair an unsupported claim.

**Ship when** a synthetic timeline proves future prices never reach the deciding agents, and you can follow a decision from evidence through review. Treat a small sample as a case history, not evidence of a durable advantage.

## Release 4 · Run it unattended

**Question** Can I trust the desk to finish once, explain failures and respect my budget?

- Start with one opt-in after-close job. Give each scheduled run a unique identity. Persist progress and reconcile interrupted writes before retrying. Enforce daily spend limits across retries. Fail closed on missing or stale inputs.
- Show last successful run, freshness, spend and failures. Add a pause control, database migrations, backup and restore, and a short recovery guide.
- Keep live data private. If publishing a portfolio demo, use only synthetic data and disable paid calls.

**Ship when** restarting during a job cannot duplicate a paper trade, an exhausted budget prevents new calls, and a restored database preserves the decision history.

## When to expand

Add a second company when you want to test whether the team can allocate limited cash between competing ideas. Extract a reusable harness when another workflow needs the same experiment and replay features. Revisit intraday trading only if you can name a question daily data cannot answer.

Until then, keep the existing local setup, offline demo, read-only agent tools, code-enforced risk limits and single ledger write path. No broker integration.
