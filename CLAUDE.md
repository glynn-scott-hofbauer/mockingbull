# mockingbull

A paper-trading app for learning agentic-first design. No real money, ever.
See README.md for the architecture and layout.

## Commands

- Set up: `uv sync`
- App: `uv run mockingbull ui` (opens on the offline demo)
- Demo in the terminal: `uv run mockingbull demo`
- Live run (needs a key in `.env`, costs money): `uv run mockingbull run`
- Tests: `uv run pytest`, and `npm test --prefix frontend`
- After any change in `frontend/`, or to an API model: `npm run build --prefix frontend`, and
  commit the result in `src/mockingbull/web/static/`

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
- Scoring code and expected answers never reach an agent's inputs, tools or instructions.
- Tests run offline with a fake model, or the real SDK on a mock HTTP transport.
- Spending caps for live runs live in plain code (`claude_model.py`).
- The web app only observes: the pipeline emits events (`events.py`), `recorder.py` records
  them. The API can start a run and reset the demo. It can't place a trade or change a limit.
- Capture agent assignments and the exact application input string at `Model.run`.
  Keep provider messages, headers, credentials, environment settings and hidden reasoning
  outside the snapshot. Use the existing configured model ID and keep run summaries small.
- Offline experiments (`review_experiment.py`) stay off the trading path: they do not import
  the registry, ledger, risk limits, scoring, API or UI.
- All trading, risk and portfolio maths stays in Python. The frontend only formats.
- Demo and live never mix, and nothing falls back from live to demo data. Label made-up data.
- The app shows recorded evidence, never invented reasoning, and only agents in the registry.
- Frontend colours and type come from the tokens in `frontend/src/index.css`.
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
