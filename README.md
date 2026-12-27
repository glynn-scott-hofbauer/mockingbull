# mockingbull

A paper-trading app for learning agentic-first design. AI agents study a company
and report to an executive agent, which proposes paper trades. Plain code decides
whether each trade is allowed and records it.

**No real money, ever.** There is no broker connection, and none is planned.
Nothing here is investment advice.

## Status

Milestone 1 of 4: the risk check and paper ledger work. **There are no agents
yet**, so the demo uses hardcoded proposals. See the [roadmap](#roadmap).

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It
installs Python for you if necessary.

Set up:

```bash
uv sync
```

Run the demo:

```bash
uv run mockingbull demo
```

After setup, the demo works offline with no API key. It uses a made-up price and
saves nothing. You'll see one trade approved and two rejected, with the reasons.

Run the tests, which also work offline:

```bash
uv run pytest
```

## Architecture

Solid boxes exist today. Dashed boxes are planned.

```mermaid
flowchart LR
    data["Data<br/>(read-only)"] --> sme["Company SME agent"]
    sme --> v1["Validate"] --> exec["Executive agent"]
    exec --> v2["Validate proposal"]
    v2 --> risk["Risk check<br/>(plain code)"]
    risk -->|approved| ledger[("Paper ledger")]
    risk -->|rejected| reasons["Reasons"]

    classDef planned stroke-dasharray: 5 5
    class data,sme,v1,exec planned
```

- **Agents only propose.** A proposal holds a ticker, a side, a whole number of
  shares and a rationale. It has no price, because prices come from data.
- **One way in.** `Ledger.submit` is the only method that records a trade. It
  validates the proposal, runs the risk check and writes the trade in one step.
- **Trades are the source of truth.** Cash and positions are worked out from the
  recorded trades.

These limits protect against anything an agent *says*. They can't protect against
someone editing the code, which is why agents get read-only tools and never get to
run code.

## Project layout

```
src/mockingbull/
  models.py   Trade proposals and quotes, with their validation
  risk.py     The hard risk limits and the check
  ledger.py   The paper ledger (SQLite)
  cli.py      The command line
tests/        Offline tests; network access is blocked
```

## Risk limits

These live in [`risk.py`](src/mockingbull/risk.py). A trade must pass all of them.
Percentages are of the total portfolio value, which starts at $100,000 in paper
cash.

| Limit | Value | Applies to |
|---|---|---|
| Largest single trade | 5% | Buys and sells |
| Largest position after the trade | 10% | Buys |
| Cash left after the trade | At least 20% | Buys |
| Trades per day (UTC) | 5 | Buys and sells |
| Age of any price used | At most 4 days | The traded ticker and everything held |
| Shorting and borrowing | Never | Everything |

Two consequences to know about:

- If one holding has no recent price, all trading stops, because the portfolio
  can't be valued.
- Closing a full 10% position takes at least two trades.

## How to add an agent

Not possible yet; this arrives in milestone 2. The design goal is one new file or
folder plus one line to register it, without editing any other agent. Every agent
will follow one contract: inputs, read-only tools, structured output, and explicit
failure.

## Roadmap

1. **Risk check and paper ledger** (done)
2. **Agent pipeline:** the shared contract, an Apple SME, the executive agent and a
   fake model, so the whole demo runs offline
3. **Live model:** real Claude calls on the demo data, with a cap on steps and tokens
4. **Live data:** SEC EDGAR filings and end-of-day prices, which completes the MVP
5. **Visual interface:** a polished, intuitive local web app around all of it. Start a
   run and watch the agents work, open a report to see the evidence behind each claim,
   see why a trade was approved or rejected, and follow the paper portfolio. It still
   starts with one command and has an offline demo, and it can't change the risk limits

Later: a market analyst, a flow watcher, more companies, scheduled runs and
performance tracking.
