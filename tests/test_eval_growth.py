"""The scorer must separate real citations from correct arithmetic.

Ids and expected values are written out, so changing the fixture fails a test.
"""

import ast
import copy
import json
import sys
from itertools import permutations
from pathlib import Path

import pytest

import mockingbull
from mockingbull.eval_growth import growth_case, score_growth

Y1 = "AAPL:revenue:Y1"
Y2 = "AAPL:revenue:Y2"
PACKAGE = Path(mockingbull.__file__).parent


def facts(prior=100, latest=110):
    return [{"id": Y1, "value": prior}, {"id": Y2, "value": latest}]


def answer(growth_bps=1000, sources=(Y1, Y2)):
    return {"growth_bps": growth_bps, "sources": list(sources)}


def statuses(score):
    """Verdict, source coverage, arithmetic."""
    checks = score["checks"]
    assert set(checks) == {"source_coverage", "arithmetic"}
    assert all(check["reason"] for check in checks.values())
    return score["verdict"], checks["source_coverage"]["status"], checks["arithmetic"]["status"]


def test_the_case_is_the_shared_format():
    case = growth_case()
    assert case == {
        "facts": [{"id": Y1, "value": 100}, {"id": Y2, "value": 110}],
        "draft": {"growth_bps": -9000, "sources": [Y1, Y2]},
    }
    assert json.loads(json.dumps(case)) == case


def test_each_case_is_fresh():
    case = growth_case()
    case["facts"][0]["value"] = 0
    case["draft"]["sources"].clear()
    assert growth_case()["facts"] == facts()
    assert growth_case()["draft"] == answer(-9000)


def test_the_draft_cites_correctly_but_is_wrong():
    case = growth_case()
    score = score_growth(case["facts"], case["draft"])
    assert statuses(score) == ("fail", "pass", "fail")
    reason = score["checks"]["arithmetic"]["reason"]
    assert reason == "100 to 110 is +1000 basis points, not -9000"


def test_the_right_answer_passes():
    score = score_growth(facts(), answer(1000))
    assert statuses(score) == ("pass", "pass", "pass")
    assert json.loads(json.dumps(score)) == score


@pytest.mark.parametrize("claimed", [999, 1001, -1000, 0, 10])
def test_near_misses_fail(claimed):
    assert statuses(score_growth(facts(), answer(claimed))) == ("fail", "pass", "fail")


@pytest.mark.parametrize(
    ("sources", "expected"),
    [
        ([Y1, Y2, "AAPL:revenue:Y3"], "cites unknown facts: AAPL:revenue:Y3"),
        ([Y1], f"does not cite: {Y2}"),
        ([Y2], f"does not cite: {Y1}"),
        ([], f"does not cite: {Y1}, {Y2}"),
        (
            [Y1, "AAPL:revenue:Y3"],
            f"cites unknown facts: AAPL:revenue:Y3; does not cite: {Y2}",
        ),
    ],
)
def test_invented_or_missing_sources_fail(sources, expected):
    """The sum is right in each of these, so only the sources can fail it."""
    score = score_growth(facts(), answer(sources=sources))
    assert statuses(score) == ("fail", "fail", "pass")
    assert score["checks"]["source_coverage"]["reason"] == expected


def test_other_real_facts_may_be_cited():
    extra = {"id": "AAPL:net_income:Y2", "value": 22}
    score = score_growth([*facts(), extra], answer(sources=[Y1, Y2, extra["id"]]))
    assert statuses(score) == ("pass", "pass", "pass")


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ([], f"no fact for {Y1}"),
        (facts()[1:], f"no fact for {Y1}"),
        (facts()[:1], f"no fact for {Y2}"),
        ([*facts(), {"id": Y2, "value": 120}], f"more than one fact for {Y2}"),
        (facts(prior=0), f"growth is undefined from a baseline of 0 ({Y1})"),
        (facts(prior=-5), f"growth is undefined from a baseline of -5 ({Y1})"),
        (facts(latest=110.5), f"{Y2} is not a whole number: 110.5"),
        (facts(prior=True), f"{Y1} is not a whole number: True"),
    ],
)
def test_unusable_facts_are_unscorable(given, expected):
    """Neither a pass nor a fail, whatever the answer says."""
    for given_answer in (answer(1000), answer(-9000), answer(sources=[])):
        score = score_growth(given, given_answer)
        assert statuses(score) == ("unscorable", "unscorable", "unscorable")
        assert {check["reason"] for check in score["checks"].values()} == {expected}


@pytest.mark.parametrize(
    ("prior", "latest", "expected"),
    [
        (3, 4, 3333),  # 3333.33...
        (3, 5, 6667),  # 6666.66...
        (3, 2, -3333),
        (20_000, 20_001, 0),  # exactly 0.5
        (20_000, 20_003, 2),  # exactly 1.5
        (20_000, 20_005, 2),  # exactly 2.5
        (20_000, 19_997, -2),  # exactly -1.5
        (100, 0, -10_000),
        # A float would lose the last digit of these.
        (10**20, 2 * 10**20 + 10**16, 10_001),
        (1, 10**17 + 2, (10**17 + 1) * 10_000),
    ],
)
def test_rounding(prior, latest, expected):
    given = facts(prior, latest)
    assert score_growth(given, answer(expected))["verdict"] == "pass"
    assert score_growth(given, answer(expected + 1))["verdict"] == "fail"
    assert score_growth(given, answer(expected - 1))["verdict"] == "fail"


@pytest.mark.parametrize("claimed", [1000.0, "1000", None, True])
def test_malformed_growth_fails(claimed):
    assert statuses(score_growth(facts(), answer(claimed))) == ("fail", "pass", "fail")


@pytest.mark.parametrize("sources", [None, Y1, [Y1, Y2, None], [Y1, [Y2]]])
def test_malformed_sources_fail(sources):
    given = {"growth_bps": 1000, "sources": sources}
    assert statuses(score_growth(facts(), given)) == ("fail", "fail", "pass")


def test_an_empty_answer_fails():
    assert statuses(score_growth(facts(), {})) == ("fail", "fail", "fail")


@pytest.mark.parametrize("growth_bps", [1000, -9000])
def test_order_and_repetition_change_nothing(growth_bps):
    given = [*facts(), {"id": "AAPL:net_income:Y2", "value": 22}]
    sources = [Y1, Y2, "made:up:1", "made:up:2"]
    expected = score_growth(given, answer(growth_bps, sources))
    for some_facts in permutations(given):
        for some_sources in permutations(sources):
            inputs = (list(some_facts), answer(growth_bps, some_sources))
            before = copy.deepcopy(inputs)
            assert score_growth(*inputs) == expected
            assert score_growth(*inputs) == expected
            assert inputs == before  # scoring doesn't alter what it was given
    assert score_growth(given, answer(growth_bps, sources * 2)) == expected


def test_prose_is_not_scored():
    """A known gap: a false sentence beside the right number still passes."""
    given = {**answer(1000), "summary": "Revenue fell 90%."}
    assert score_growth(facts(), given)["verdict"] == "pass"


def imports(file):
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield node.module
            yield from (f"{node.module}.{alias.name}" for alias in node.names)


def test_the_scorer_uses_only_the_standard_library():
    used = {name.split(".")[0] for name in imports(PACKAGE / "eval_growth.py")}
    assert used <= sys.stdlib_module_names


def test_agents_cannot_reach_the_answer_key():
    names = ("claude_model", "contract", "data", "events", "models", "runner", "tools")
    files = [*(PACKAGE / "agents").rglob("*.py"), *(PACKAGE / f"{name}.py" for name in names)]
    assert len(files) >= 8
    for file in files:
        assert "mockingbull.eval_growth" not in set(imports(file)), file.name
