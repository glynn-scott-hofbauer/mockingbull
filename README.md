# mockingbull

A paper-trading app for learning agentic-first design. AI agents study a company
and report to an executive agent, which proposes paper trades. Plain code decides
whether each trade is allowed and records it.

**No real money, ever.** There is no broker connection, and none is planned.
Nothing here is investment advice.

## Status

All five first milestones are done. An Apple expert agent reads real filings and
prices, an executive agent decides, and allowed trades go into a paper ledger. A local
web app shows every step, and an offline demo does the same with scripted agents and
made-up data. See the [roadmap](#roadmap) for what could come next.

![The agent command center after the risk engine rejects a trade in the demo](docs/agents.png)

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It
installs Python for you if necessary.

Set up:

```bash
uv sync
```

Open the app:

```bash
uv run mockingbull ui
```

It opens in your browser on the **Demo** workspace, which works offline with no API key.
The demo starts with a few months of made-up history. Pick **Run analysis** and choose a
story, such as a greedy executive or a made-up source, to watch it go through the real
pipeline and risk check. Demo runs disappear when you stop the app.

To see the same idea in the terminal instead, run `uv run mockingbull demo`.

![The overview, with made-up demo data](docs/overview.png)

### Run it for real

This uses a real Claude model on real Apple data. The trades are still pretend, but
the model **costs real money**. You need three settings:

| Setting | What it is |
|---|---|
| `ANTHROPIC_API_KEY` | A [Claude API key](https://platform.claude.com/keys/api-keys) |
| `TIINGO_API_KEY` | A free key from [Tiingo](https://www.tiingo.com), for prices |
| `SEC_CONTACT` | A name and email. The SEC refuses automated visitors that don't give an email address; it's sent only to them |

Copy the example settings file, then fill in `.env`, which git ignores:

```bash
cp .env.example .env
```

Then switch the app to **Live** and pick **Run analysis**. It shows the most the run
should cost and asks before spending anything. Or start one from the terminal, which
doesn't ask:

```bash
uv run mockingbull run
```

Either way, it makes one pass through the pipeline. Trades and a record of each run are
saved in `data/paper.db` and carry over to the next one. To start again with $100,000,
delete that file.

[Spending caps](#spending-caps) limit what a run can use. The default model requires
Anthropic to keep your requests for 30 days. To use another Claude model, set
`MOCKINGBULL_MODEL` in `.env`.

**Keep the data to yourself.** Tiingo's free plan is for personal use and doesn't
allow sharing its prices. Downloads and the ledger stay in `data/`, which git ignores.
Recent prices are also sent to the Claude API as part of each run.

### Run the tests

These also work offline:

```bash
uv run pytest
```

## Architecture

```mermaid
flowchart LR
    data["SEC filings and prices<br/>(read-only)"] -->|tools| sme["Apple SME agent"]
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
  a real one. `eval_growth.py` scores the two separately for one made-up case. It isn't
  part of a run.
- **One way in.** `Ledger.submit` is the only method that records a trade. It
  validates the proposal, runs the risk check and writes the trade in one step.
- **Trades are the source of truth.** Cash and positions are worked out from the
  recorded trades.

These limits protect against anything an agent *says*. They can't protect against
someone editing the code, which is why agents get read-only tools and never get to
run code. A test checks that agent code never imports the ledger or the risk limits.

### The web app

```mermaid
flowchart LR
    pipeline["Pipeline"] -->|events| recorder["Recorder"]
    recorder --> history[("Run history")]
    recorder -->|live updates| server["Local server"]
    history --> server
    ledger[("Paper ledger")] --> server
    server --> browser["Browser"]
    browser -->|start a run| server
```

- **It watches and never decides.** The pipeline announces each step, and a recorder
  writes it down: what was read, what was claimed, every limit checked, durations,
  tokens and cost. The screens show that record. The only things the browser can do are
  start a run and reset the demo.
- **The sums are done in Python.** The browser gets finished figures and formats them.
  Limits shown on screen come from `risk.py`, so there is no second copy.
- **It shows what agents wrote,** not a guess at how they thought.
- **Run detail records what each invoked agent received.** In `GET /api/{mode}/runs/{id}`,
  each entry in `agents` includes `instructions`, `model` and `input_json`. The input
  is the exact JSON string passed to the model adapter, including the reports and
  pre-trade portfolio for the executive. The instructions are the agent's assignment.
  Provider-added reply rules, message wrappers, tool schemas, headers, credentials,
  environment settings and hidden reasoning are outside this snapshot. The model ID
  is the configured ID and is `null` when unavailable, including in the demo. Agents
  that haven't started and older records have `null` for all three fields. An agent
  that fails after invocation keeps its snapshot. These fields appear in the run
  detail and its live stream.
- **Demo and live never mix.** Each has its own file, and its name is in every address.
  If live prices can't be updated, the app says so and shows the last saved ones. It
  never falls back to demo data.
- **It stays on your computer.** The server only accepts connections from the machine
  it runs on, and other websites can't make it start a run. Keys are read from `.env`
  by the server and never sent to the browser.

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
  edgar.py        Fundamentals from SEC filings
  tiingo.py       End-of-day prices
  fetch.py        Downloads, with a local copy
  claude_model.py Runs an agent on a real Claude model, with spending caps
  pipeline.py     Analysts, then executive, then ledger
  models.py       Trade proposals and quotes, with their validation
  risk.py         The hard risk limits and the check
  ledger.py       The paper ledger (SQLite)
  fake_model.py   A scripted stand-in for a real model
  review_experiment.py  Offline: what an independent reviewer is shown
  demo.py         The demo's made-up data and scripts
  live.py         A run with the real model and real data
  eval_growth.py  Scores a growth answer: its sources, and its sum
  events.py       What the pipeline announces as it goes
  recorder.py     Turns those events into a record of the run
  records.py      What a record holds
  history.py      Saves records and the prices they used
  performance.py  Holdings, gains and value over time
  report.py       Prints results
  cli.py          The command line
  web/
    server.py     The local server and its API
    workspaces.py Demo and live, and running in the background
    demo_story.py The demo's past, its stories and made-up prices
    static/       The built interface (generated)
frontend/src/
  pages/          One file per screen
  components/     app/ (the shell, tables, chart), runs/ (how a run is shown), ui/ (basics)
  lib/            API types (generated), data loading and formatting
  index.css       Colours, type and other design tokens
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

## What isn't modelled

Trades fill at the latest closing price, with no fees. Dividends are ignored. **Stock
splits aren't handled:** after one, the ledger still holds the old number of shares at
the new price, so the portfolio's value would be wrong.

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
       title="Microsoft expert",
       specialty="company",  # its icon and label in the app; contract.py lists them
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

   It now has a place in the app's diagram, agent list and run records, with nothing to
   change in `frontend/`.

3. For the demos, also add a script for it to each scenario in `demo.py` and to
   `Story.scripts` in `web/demo_story.py`, and made-up data for its company to
   `DemoData` and `DemoMarket`. Without them the new agent fails, and the demos make no
   trade. Live runs need nothing more for a US company that files with the
   SEC, though some report under different names, so a few figures may be missing.

If it needs something new to read, add a tool to `tools.py`. Tools receive market data
and nothing else, so they can't change anything.

## Changing the interface

Running the app doesn't need Node, because the built interface is committed. Changing it
needs [Node](https://nodejs.org) 22.12 or newer:

```bash
npm ci --prefix frontend
```

Start the app with `uv run mockingbull ui --no-open`, and in a second terminal start the
interface, which updates as you edit:

```bash
npm run dev --prefix frontend
```

When you're done, build it and commit the result. A Python test fails if you forget:

```bash
npm run build --prefix frontend
```

The build also generates the API types from the Python code, so a mismatch between the
two is a build error. The interface's own tests run with `npm test --prefix frontend`.

It uses React, TypeScript, Tailwind, Radix, React Flow, Recharts and Lucide icons. The
[Geist](https://vercel.com/font) fonts are bundled under the SIL Open Font License.

## Roadmap

1. **Risk check and paper ledger** (done)
2. **Agent pipeline** (done): the shared contract, an Apple SME, the executive agent
   and a fake model, so the whole demo runs offline
3. **Live model** (done): real Claude calls on the demo data, capped steps and tokens
4. **Live data** (done): SEC EDGAR filings and end-of-day prices, completing the MVP
5. **Visual interface** (done): a local web app to start runs, watch the agents work,
   see the evidence behind each claim and why a trade was approved or rejected, and
   follow the paper portfolio

Later: a market analyst, a flow watcher, more companies and scheduled runs.
