# mockingbull

A paper-trading app for learning agentic-first design. No real money, ever.
See README.md for the architecture and layout.

## Commands

- Set up: `uv sync`
- Demo: `uv run mockingbull demo`
- Live run (needs a key in `.env`, costs money): `uv run mockingbull run`
- Tests: `uv run pytest`

## Approach

- MVP first, then layer complexity. Don't build for needs we don't have.
- Starting it stays trivial: one setup command, one run command, and a demo that
  works offline with no API key.

## Design rules

- Hard risk limits live in plain code (`risk.py`). No agent can change or bypass them.
- `Ledger.submit` is the only way to record a trade, and it always runs the risk check.
- Every agent follows one shared contract: inputs, read-only tools, structured output,
  explicit failure (`contract.py`). Adding one means adding one file in `agents/` and
  listing it in `agents/registry.py`, without editing the others.
- Any agent failure ends the run without a trade.
- Agents and tools never import the ledger, risk limits or pipeline. A test enforces it.
- Code validates agent output before anything acts on it (`runner.py`). Analysts must
  cite facts they actually read.
- Prices come from data, never from an agent.
- Data sources raise `DataError` when they fail, and return nothing for an unknown ticker.
- Tests run offline with a fake model, or the real SDK on a mock HTTP transport.
- Spending caps for live runs live in plain code (`claude_model.py`).
- Never make a paid API call without the owner's go-ahead.

## This repo is public

- Never commit secrets or personal details. They go in `.env` (gitignored), with
  placeholders in `.env.example`.
- Don't commit licensed market data or paste it into PRs: Tiingo's free plan is for
  personal use only. It stays in `data/` (gitignored). Demo and test data is made up.
- Check the full diff before every commit.

## Git workflow

- `main` always runs. Never commit to it directly.
- Pull the latest `main`, then use one branch per logical piece of work: `feat/`,
  `fix/` or `docs/`.
- Update README.md and this file in the same PR as any change that affects them.
- When the work is done and tests pass, push and open a PR with: what changed, why,
  how to try it, and what's untested.
- Then stop. The owner reviews and merges. Claude never merges.
