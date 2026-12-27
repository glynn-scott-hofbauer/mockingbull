"""An offline experiment: what does a reviewer actually see?

The trading pipeline runs agents, then the ledger. This module does not. It records
who was given which snapshot, so you can see whether an independent reviewer's first
pass had the draft or only the facts.

Both variants use the same frozen scripted draft. The baseline returns it. Independent
review records a calculation from the facts, then a second step that may correct the
draft. Scripted behaviour is a `Reviewer` you can replace; the orchestrator only
wires the steps.

Everything here is labelled scripted. There is no model, so usage is unavailable.
A scripted correction that always does the sum proves the handoff, not that a model
would catch the same mistake.
"""

from __future__ import annotations

import copy
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Literal, Protocol, TypedDict

PRIOR = "AAPL:revenue:Y1"
LATEST = "AAPL:revenue:Y2"

Variant = Literal["baseline", "independent_review"]
Status = Literal["ok", "failed"]


class GrowthFact(TypedDict):
    id: str
    value: int  # whole billions


class GrowthAnswer(TypedDict):
    growth_bps: int
    sources: list[str]


class StepRecord(TypedDict):
    id: str
    parent_id: str | None
    actor: str
    assignment: str
    input: dict[str, Any]
    output: dict[str, Any] | None
    failure: str | None
    scripted: Literal[True]


class ReviewRun(TypedDict):
    variant: Variant
    steps: list[StepRecord]
    final_answer: GrowthAnswer | None
    status: Status
    scripted: Literal[True]
    model_usage: None


@dataclass(frozen=True)
class ReviewFailure:
    """A reviewer step produced nothing usable. The run ends."""

    reason: str


class Reviewer(Protocol):
    """The scripted actor. Tests inject a different one; the orchestrator does not."""

    def calculate(self, facts: Sequence[GrowthFact]) -> GrowthAnswer | ReviewFailure:
        """Use only the facts. Must not be given the draft."""

    def compare(
        self, calculation: GrowthAnswer, draft: GrowthAnswer
    ) -> GrowthAnswer | ReviewFailure:
        """See the calculation and the draft. Return a corrected answer if needed."""


class ScriptedReviewer:
    """Does the growth sum from the two revenue facts, then applies it to the draft."""

    def calculate(self, facts: Sequence[GrowthFact]) -> GrowthAnswer | ReviewFailure:
        values: dict[str, int] = {}
        for fact in facts:
            fact_id = fact.get("id")
            value = fact.get("value")
            if not isinstance(fact_id, str) or type(value) is not int:
                return ReviewFailure("facts must be id and whole-billion value pairs")
            values[fact_id] = value
        if PRIOR not in values or LATEST not in values:
            return ReviewFailure(f"need {PRIOR} and {LATEST}")
        prior, latest = values[PRIOR], values[LATEST]
        if prior == 0:
            return ReviewFailure("prior revenue is zero, so growth is undefined")
        growth_bps = round(Fraction(latest - prior, prior) * 10_000)
        return {"growth_bps": growth_bps, "sources": [PRIOR, LATEST]}

    def compare(
        self, calculation: GrowthAnswer, draft: GrowthAnswer
    ) -> GrowthAnswer | ReviewFailure:
        if draft.get("growth_bps") == calculation["growth_bps"]:
            return _copy_answer(draft)
        return _copy_answer(calculation)


def growth_case() -> dict[str, Any]:
    """The shared fixture: made-up revenue, and a draft that cites it but gets the sign wrong."""
    return {
        "facts": [{"id": PRIOR, "value": 100}, {"id": LATEST, "value": 110}],
        "draft": {"growth_bps": -9000, "sources": [PRIOR, LATEST]},
    }


def run_review(
    facts: Sequence[GrowthFact],
    draft: GrowthAnswer,
    variant: Variant,
    reviewer: Reviewer | None = None,
) -> ReviewRun:
    """Run one variant. `reviewer` is for tests; omit it to use the scripted default."""
    facts_in = copy.deepcopy(list(facts))
    draft_in = _copy_answer(draft)
    actor = reviewer if reviewer is not None else ScriptedReviewer()

    if variant == "baseline":
        step = _step(
            id="return_draft",
            parent_id=None,
            actor="orchestrator",
            assignment="return the frozen scripted draft",
            input={"draft": _copy_answer(draft_in)},
            output=_copy_answer(draft_in),
        )
        return _run("baseline", [step], _copy_answer(draft_in), "ok")

    if variant != "independent_review":
        raise ValueError(f"unknown variant: {variant!r}")

    calc_input = {"facts": copy.deepcopy(facts_in)}
    calculation = actor.calculate(copy.deepcopy(facts_in))
    if isinstance(calculation, ReviewFailure):
        step = _step(
            id="review.calculate",
            parent_id=None,
            actor="reviewer",
            assignment="record a calculation from the facts only",
            input=calc_input,
            failure=calculation.reason,
        )
        return _run("independent_review", [step], None, "failed")

    calc_out = _copy_answer(calculation)
    calc_step = _step(
        id="review.calculate",
        parent_id=None,
        actor="reviewer",
        assignment="record a calculation from the facts only",
        input=calc_input,
        output=calc_out,
    )

    compare_input = {
        "calculation": _copy_answer(calc_out),
        "draft": _copy_answer(draft_in),
    }
    compared = actor.compare(_copy_answer(calc_out), _copy_answer(draft_in))
    if isinstance(compared, ReviewFailure):
        compare_step = _step(
            id="review.compare",
            parent_id="review.calculate",
            actor="reviewer",
            assignment="see the calculation and the draft, and correct if needed",
            input=compare_input,
            failure=compared.reason,
        )
        return _run("independent_review", [calc_step, compare_step], None, "failed")

    answer = _copy_answer(compared)
    compare_step = _step(
        id="review.compare",
        parent_id="review.calculate",
        actor="reviewer",
        assignment="see the calculation and the draft, and correct if needed",
        input=compare_input,
        output=answer,
    )
    return _run("independent_review", [calc_step, compare_step], answer, "ok")


def _copy_answer(answer: GrowthAnswer) -> GrowthAnswer:
    return {
        "growth_bps": answer["growth_bps"],
        "sources": list(answer["sources"]),
    }


def _step(
    *,
    id: str,
    parent_id: str | None,
    actor: str,
    assignment: str,
    input: dict[str, Any],
    output: dict[str, Any] | None = None,
    failure: str | None = None,
) -> StepRecord:
    return {
        "id": id,
        "parent_id": parent_id,
        "actor": actor,
        "assignment": assignment,
        "input": input,
        "output": output,
        "failure": failure,
        "scripted": True,
    }


def _run(
    variant: Variant, steps: list[StepRecord], final_answer: GrowthAnswer | None, status: Status
) -> ReviewRun:
    return {
        "variant": variant,
        "steps": steps,
        "final_answer": final_answer,
        "status": status,
        "scripted": True,
        "model_usage": None,
    }
