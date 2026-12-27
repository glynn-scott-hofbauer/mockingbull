"""What the independent reviewer is shown, and what the orchestrator records."""

import ast
import json
from pathlib import Path

import mockingbull
from mockingbull.review_experiment import (
    LATEST,
    PRIOR,
    ReviewFailure,
    growth_case,
    run_review,
)

# Same shape as EVAL-01. Duplicated on purpose: the two sessions stay independent.
FACTS = [{"id": PRIOR, "value": 100}, {"id": LATEST, "value": 110}]
DRAFT = {"growth_bps": -9000, "sources": [PRIOR, LATEST]}
CORRECT = {"growth_bps": 1000, "sources": [PRIOR, LATEST]}


def test_shared_fixture_matches_the_contract():
    case = growth_case()
    assert case == {"facts": FACTS, "draft": DRAFT}
    assert json.loads(json.dumps(case)) == case


def test_baseline_returns_the_frozen_draft_and_leaves_it_intact():
    draft = {"growth_bps": -9000, "sources": [PRIOR, LATEST]}
    result = run_review(FACTS, draft, "baseline")
    draft["growth_bps"] = 0
    draft["sources"].clear()
    assert result["variant"] == "baseline"
    assert result["status"] == "ok"
    assert result["scripted"] is True
    assert result["model_usage"] is None
    assert result["final_answer"] == DRAFT
    assert [step["id"] for step in result["steps"]] == ["return_draft"]
    step = result["steps"][0]
    assert step["parent_id"] is None
    assert step["actor"] == "orchestrator"
    assert step["assignment"]
    assert step["scripted"] is True
    assert step["failure"] is None
    assert step["input"] == {"draft": DRAFT}
    assert step["output"] == DRAFT


def test_initial_reviewer_never_sees_the_draft():
    result = run_review(FACTS, DRAFT, "independent_review")
    first = result["steps"][0]
    assert first["id"] == "review.calculate"
    assert first["parent_id"] is None
    assert first["actor"] == "reviewer"
    assert first["input"] == {"facts": FACTS}
    assert "draft" not in first["input"]
    dumped = json.dumps(first["input"])
    assert "growth_bps" not in dumped
    assert "-9000" not in dumped
    assert first["output"] == CORRECT


def test_independent_review_corrects_the_wrong_draft_and_leaves_the_original():
    draft = {"growth_bps": -9000, "sources": [PRIOR, LATEST]}
    result = run_review(FACTS, draft, "independent_review")
    assert result["status"] == "ok"
    assert result["final_answer"] == CORRECT
    assert draft == DRAFT
    compare = result["steps"][1]
    assert compare["id"] == "review.compare"
    assert compare["parent_id"] == "review.calculate"
    assert compare["input"] == {"calculation": CORRECT, "draft": DRAFT}
    assert compare["output"] == CORRECT
    assert result["model_usage"] is None
    assert result["scripted"] is True


def test_reviewer_agrees_when_the_draft_already_matches_the_calculation():
    result = run_review(FACTS, CORRECT, "independent_review")
    assert result["status"] == "ok"
    assert result["final_answer"] == CORRECT
    assert result["steps"][0]["output"] == CORRECT
    assert result["steps"][1]["input"]["draft"] == CORRECT
    assert result["steps"][1]["output"] == CORRECT


def test_failed_calculate_ends_explicitly_and_skips_compare():
    class Broken:
        def calculate(self, facts):
            return ReviewFailure("could not read the facts")

        def compare(self, calculation, draft):
            raise AssertionError("compare must not run after a failed calculate")

    result = run_review(FACTS, DRAFT, "independent_review", reviewer=Broken())
    assert result["status"] == "failed"
    assert result["final_answer"] is None
    assert [step["id"] for step in result["steps"]] == ["review.calculate"]
    assert result["steps"][0]["failure"] == "could not read the facts"
    assert result["steps"][0]["output"] is None
    assert result["steps"][0]["input"] == {"facts": FACTS}


def test_failed_compare_ends_explicitly_after_the_calculation():
    class BrokenCompare:
        def calculate(self, facts):
            return CORRECT

        def compare(self, calculation, draft):
            return ReviewFailure("refused to judge the draft")

    result = run_review(FACTS, DRAFT, "independent_review", reviewer=BrokenCompare())
    assert result["status"] == "failed"
    assert result["final_answer"] is None
    assert [step["id"] for step in result["steps"]] == ["review.calculate", "review.compare"]
    assert result["steps"][0]["failure"] is None
    assert result["steps"][1]["failure"] == "refused to judge the draft"
    assert result["steps"][1]["output"] is None


def test_wrong_reviewer_is_passed_through_for_the_scorer():
    """The orchestrator records what the reviewer said. It does not score it."""
    wrong = {"growth_bps": 5000, "sources": [PRIOR, LATEST]}

    class Wrong:
        def calculate(self, facts):
            assert facts == FACTS
            return wrong

        def compare(self, calculation, draft):
            assert calculation == wrong
            assert draft == DRAFT
            return calculation

    result = run_review(FACTS, DRAFT, "independent_review", reviewer=Wrong())
    assert result["status"] == "ok"
    assert result["final_answer"] == wrong
    assert result["final_answer"] != CORRECT
    assert result["final_answer"] != DRAFT


def test_result_is_json_compatible():
    result = run_review(FACTS, DRAFT, "independent_review")
    assert json.loads(json.dumps(result)) == result


def test_experiment_stays_off_the_trading_path():
    """This module must not import the registry, scorer, ledger, API or UI."""
    path = Path(mockingbull.__file__).parent / "review_experiment.py"
    imported: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
            imported.update(f"{node.module}.{alias.name}" for alias in node.names)
    banned = {
        "mockingbull.agents",
        "mockingbull.agents.registry",
        "mockingbull.eval_growth",
        "mockingbull.ledger",
        "mockingbull.pipeline",
        "mockingbull.risk",
        "mockingbull.web",
        "mockingbull.web.server",
    }
    assert not imported & banned, imported & banned
    assert "mockingbull" not in imported
