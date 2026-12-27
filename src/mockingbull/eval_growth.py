"""Scores a revenue growth answer: did it cite the right facts, and is the sum right?

The runner proves that cited facts are real, not that the answer follows from them.
Here the two are separate checks, so an answer can pass one and fail the other.

Growth is in basis points: 1000 means 10%. The sum is exact, then rounded to the
nearest whole basis point. An exact half goes to the even neighbour, so 0.5 becomes 0
and 1.5 becomes 2. The answer must match exactly.

Only `growth_bps` and `sources` are read. Prose isn't, so a pass says nothing about a
sentence such as "revenue fell 90%", a claimed cause, or whether the facts are true.

This is the answer key. Nothing here may be shown to an agent.
"""

from collections.abc import Sequence
from fractions import Fraction
from typing import Any, Literal, TypedDict

PRIOR = "AAPL:revenue:Y1"
LATEST = "AAPL:revenue:Y2"


# These are plain dicts at run time. The types are for readers and editors, and
# nothing enforces them, so the scorer checks the values it relies on.


class GrowthFact(TypedDict):
    id: str
    value: int  # whole billions


class GrowthAnswer(TypedDict):
    growth_bps: int
    sources: list[str]


class GrowthCase(TypedDict):
    facts: list[GrowthFact]
    draft: GrowthAnswer


Status = Literal["pass", "fail", "unscorable"]


class Check(TypedDict):
    status: Status
    reason: str


class Checks(TypedDict):
    source_coverage: Check
    arithmetic: Check


class GrowthScore(TypedDict):
    verdict: Status
    checks: Checks


def growth_case() -> GrowthCase:
    """Made-up revenue, and a draft that cites it correctly but gets the sum wrong."""
    return {
        "facts": [{"id": PRIOR, "value": 100}, {"id": LATEST, "value": 110}],
        "draft": {"growth_bps": -9000, "sources": [PRIOR, LATEST]},
    }


def score_growth(facts: Sequence[GrowthFact], answer: GrowthAnswer) -> GrowthScore:
    """Score an answer. A bad answer fails; facts that can't settle it are unscorable."""
    problem = _problem(facts)
    if problem:
        unscorable: Check = {"status": "unscorable", "reason": problem}
        return {
            "verdict": "unscorable",
            "checks": {"source_coverage": unscorable, "arithmetic": unscorable.copy()},
        }

    values = {fact["id"]: fact["value"] for fact in facts}
    coverage = _source_coverage(set(values), answer.get("sources"))
    arithmetic = _arithmetic(values[PRIOR], values[LATEST], answer.get("growth_bps"))
    passed = coverage["status"] == arithmetic["status"] == "pass"
    return {
        "verdict": "pass" if passed else "fail",
        "checks": {"source_coverage": coverage, "arithmetic": arithmetic},
    }


def _problem(facts: Sequence[GrowthFact]) -> str | None:
    """Why these facts can't settle any answer, if they can't."""
    for period in (PRIOR, LATEST):
        found = [fact["value"] for fact in facts if fact["id"] == period]
        if not found:
            return f"no fact for {period}"
        if len(found) > 1:
            return f"more than one fact for {period}"
        if not _is_whole(found[0]):
            return f"{period} is not a whole number: {found[0]!r}"
        if period == PRIOR and found[0] <= 0:
            return f"growth is undefined from a baseline of {found[0]} ({PRIOR})"
    return None


def _source_coverage(known: set[str], sources: Any) -> Check:
    """Both years must be cited, and nothing invented. Other real facts are allowed."""
    if not isinstance(sources, list) or not all(isinstance(s, str) for s in sources):
        return {"status": "fail", "reason": "sources is not a list of fact ids"}
    cited = set(sources)
    problems = []
    if invented := cited - known:
        problems.append(f"cites unknown facts: {', '.join(sorted(invented))}")
    if missing := {PRIOR, LATEST} - cited:
        problems.append(f"does not cite: {', '.join(sorted(missing))}")
    if problems:
        return {"status": "fail", "reason": "; ".join(problems)}
    return {"status": "pass", "reason": "cites both years, and every source is a real fact"}


def _arithmetic(prior: int, latest: int, claimed: Any) -> Check:
    if not _is_whole(claimed):
        return {"status": "fail", "reason": f"growth_bps is not a whole number: {claimed!r}"}
    # Fraction is exact, and round() sends its ties to the even neighbour.
    expected = round(Fraction(latest - prior, prior) * 10_000)
    if claimed != expected:
        reason = f"{prior} to {latest} is {expected:+d} basis points, not {claimed:+d}"
        return {"status": "fail", "reason": reason}
    return {"status": "pass", "reason": f"{prior} to {latest} is {expected:+d} basis points"}


def _is_whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)  # True is an int in Python
