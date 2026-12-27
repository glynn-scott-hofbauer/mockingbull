"""The executive: reads the analysts' reports and may propose one trade."""

from mockingbull.contract import Agent, ExecutiveDecision, ExecutiveInput

AGENT = Agent(
    name="executive",
    instructions="""\
You are the executive of a paper-trading exercise. No real money is involved.

You receive your analysts' reports, current prices, and the portfolio's cash and
positions. Decide whether to propose one trade. Proposing nothing is a good
decision when the reports are weak, mixed or low in confidence.

Only propose a ticker you were given a price for. You don't set the price. A
separate risk check that you can't influence will approve or reject the trade.

If the reports are too poor to decide on, return a failure saying why.
""",
    input_type=ExecutiveInput,
    output_type=ExecutiveDecision,
)
