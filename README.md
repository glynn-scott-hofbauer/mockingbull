# mockingbull

A paper-trading app for learning agentic-first design. AI agents study a company
and report to an executive agent, which proposes paper trades. Plain code decides
whether each trade is allowed and records it.

**No real money, ever.** There is no broker connection, and none is planned.
Nothing here is investment advice.

## Status

Milestone 3 of 5: the whole pipeline runs, from an Apple expert agent to the paper
ledger, either with scripted agents or with a real Claude model. **The company data
is still made up.** See the [roadmap](#roadmap).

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

After setup, the demo works offline with no API key and saves nothing. It runs the
pipeline three times:

1. A sensible trade is approved and recorded.
2. The executive asks for too much, and the risk check rejects it.
3. The Apple expert cites a source that doesn't exist, so the run stops.

### Run it with a real model

This needs a [Claude API key](https://platform.claude.com/keys/api-keys) and
**costs real money**, though the trades are still pretend. Copy the example settings
file, then put your key in `.env`, which git ignores:

```bash
cp .env.example .env
```

```bash
uv run mockingbull run
```

It makes one pass through the pipeline on the made-up data and saves nothing.
[Spending caps](#spending-caps) limit what a run can use. The default model requires
Anthropic to keep your requests for 30 days. To use another Claude model, set
`MOCKINGBULL_MODEL` in `.env`.

### Run the tests

These also work offline:

```bash
uv run pytest
```

## Architecture

```mermaid
flowchart LR
    data["Data<br/>(read-only, made up for now)"] -->|tools| sme["Apple SME agent"]
    sme --> v1["Validate report<br/>and citations"]
    v1 --> exec["Executive agent"]
    exec --> v2["Validate decision"]
    v2 -->|proposal| risk["Risk check<br/>(plain code)"]
    risk -->|approved| ledger[("Paper ledger")]
    risk -->|rejected| none["No trade"]
    v1 -->|failure| none
    v2 -->|failure or no proposal| none
```

SME means subject-matter expert: an agent that studies one company.

- **Agents only propose.** A proposal holds a ticker, a side, a whole number of
  shares and a rationale. It has no price, because prices come from data.
- **Every agent is run the same way.** `runner.py` gives it its inputs and tools,
  then validates the reply. The result is a valid output or an explicit failure, and
  any failure ends the run without a trade.
- **Claims need evidence.** Every claim in a report must cite facts the agent
  actually read. This catches invented sources, but not a wrong conclusion drawn from
  a real one.
- **One way in.** `Ledger.submit` is the only method that records a trade. It
  validates the proposal, runs the risk check and writes the trade in one step.
- **Trades are the source of truth.** Cash and positions are worked out from the
  recorded trades.

These limits protect against anything an agent *says*. They can't protect against
someone editing the code, which is why agents get read-only tools and never get to
run code. A test checks that agent code never imports the ledger or the risk limits.

## Project layout

```
src/mockingbull/
  agents/
    registry.py   Every agent in use
    apple_sme.py  The Apple expert
    executive.py  Reads the reports and may propose a trade
  contract.py     What every agent takes, returns and is made of
  runner.py       Runs any agent and validates its reply
  tools.py        The read-only tools agents can be given
  data.py         What a data source looks like
  claude_model.py Runs an agent on a real Claude model, with spending caps
  pipeline.py     Analysts, then executive, then ledger
  models.py       Trade proposals and quotes, with their validation
  risk.py         The hard risk limits and the check
  ledger.py       The paper ledger (SQLite)
  fake_model.py   A scripted stand-in for a real model
  demo.py         The demo's made-up data and scripts
  live.py         A run with the real model
  report.py       Prints results
  cli.py          The command line
tests/            Offline tests; network access is blocked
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

The executive is told these limits so that it can propose trades that might pass. It
gets them as text, so it can't change them.

Two consequences to know about:

- If one holding has no recent price, all trading stops, because the portfolio
  can't be valued.
- Closing a full 10% position takes at least two trades.

## Spending caps

These apply to live runs and live in
[`claude_model.py`](src/mockingbull/claude_model.py). Reaching one ends the run
without a trade.

| Cap | Value |
|---|---|
| Tokens per run, input and output, across all agents | 40,000 |
| Tokens per reply | 10,000 |
| Requests per agent | 8 |

At the default model's price in December 2026, 40,000 tokens cost at most $0.80. A run
can go slightly over, because a request's input is only counted once it returns. For a
firm limit on your account, also set a spend limit in the Claude Console.

## How to add an agent

An analyst is one new file plus its entry in the registry. The executive receives its
report automatically.

1. Create a file in `src/mockingbull/agents/`, such as `microsoft_sme.py`:

   ```python
   from mockingbull.contract import Agent, AnalystInput, AnalystReport
   from mockingbull.tools import FUNDAMENTALS, RECENT_CLOSES

   AGENT = Agent(
       name="microsoft_sme",
       ticker="MSFT",  # leave out for an analyst that doesn't cover one company
       instructions="You are the subject-matter expert on Microsoft (MSFT). ...",
       input_type=AnalystInput,
       output_type=AnalystReport,
       tools=(FUNDAMENTALS, RECENT_CLOSES),
   )
   ```

2. List it in `src/mockingbull/agents/registry.py`:

   ```python
   from mockingbull.agents import apple_sme, executive, microsoft_sme

   ANALYSTS = (apple_sme.AGENT, microsoft_sme.AGENT)
   ```

3. For the demo, also add a script for it to each scenario in `demo.py`. While the data
   is made up, add some for its company to `DemoData` too. Without them the new agent
   fails, and the run ends without a trade.

If it needs something new to read, add a tool to `tools.py`. Tools receive market data
and nothing else, so they can't change anything.

## Roadmap

1. **Risk check and paper ledger** (done)
2. **Agent pipeline** (done): the shared contract, an Apple SME, the executive agent
   and a fake model, so the whole demo runs offline
3. **Live model** (done): real Claude calls on the demo data, capped steps and tokens
4. **Live data:** SEC EDGAR filings and end-of-day prices, which completes the MVP
5. **Visual interface:** a polished, intuitive local web app around all of it. Start a
   run and watch the agents work, open a report to see the evidence behind each claim,
   see why a trade was approved or rejected, and follow the paper portfolio. It still
   starts with one command and has an offline demo, and it can't change the risk limits

Later: a market analyst, a flow watcher, more companies, scheduled runs and
performance tracking.
