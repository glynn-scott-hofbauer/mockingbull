"""The web server: what it shows, and what it refuses to do."""

import hashlib
import json
import sqlite3
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mockingbull.web import server
from mockingbull.web.workspaces import Demo, Readiness

ROOT = Path(__file__).parent.parent
OURS = {"X-Mockingbull": "1"}


class FakeLive(Demo):
    """Stands in for the live workspace, which would need keys and the network."""

    mode = "live"

    def __init__(self):
        super().__init__(pause=0)
        self.state = Readiness(ready=True, model="claude-opus-5-6")
        self.runs = 0

    def readiness(self):
        return self.state

    def run(self, publish, story):
        self.runs += 1
        super().run(publish, story)


@pytest.fixture
def live():
    return FakeLive()


@pytest.fixture
def demo():
    return Demo(pause=0)


@pytest.fixture
def client(demo, live):
    app = server.create_app(demo, live)
    with TestClient(app, base_url="http://127.0.0.1:8321") as client:
        yield client


def finish(client, mode, body):
    """Start a run and follow its stream to the end."""
    started = client.post(f"/api/{mode}/runs", json=body, headers=OURS)
    assert started.status_code == 202, started.text
    text = client.get(f"/api/{mode}/runs/{started.json()['id']}/stream").text
    assert text.endswith("event: done\ndata: {}\n\n")
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith('data: {"id')]


def test_demo_starts_with_a_past(client):
    runs = client.get("/api/demo/runs").json()
    assert {run["status"] for run in runs} == {"approved", "rejected", "no_trade", "failed"}
    portfolio = client.get("/api/demo/portfolio").json()
    assert portfolio["holdings"][0]["shares"] == 44
    assert len(portfolio["history"]) > 50
    trades = client.get("/api/demo/trades").json()
    assert len(trades) == 5
    for trade in trades:
        run = client.get(f"/api/demo/runs/{trade['run_id']}").json()
        assert run["trade"]["id"] == trade["id"]


def test_demo_run_streams_to_its_verdict(client):
    updates = finish(client, "demo", {"story": "greedy"})
    assert updates[-1]["status"] == "rejected"
    assert client.get("/api/demo/runs").json()[0]["id"] == updates[-1]["id"]
    assert client.get("/api/status").json()["active_run"] is None


def test_run_detail_exposes_demo_inputs_and_summary_omits_them(client):
    final = finish(client, "demo", {"story": "sensible"})[-1]
    response = client.get(f"/api/demo/runs/{final['id']}")
    assert response.status_code == 200
    detail = response.json()
    assert detail["agents"] == final["agents"]
    analyst, executive = detail["agents"]
    for agent in (analyst, executive):
        assert agent["instructions"]
        assert agent["model"] is None
        assert agent["usage"] is None

    assert json.loads(analyst["input_json"])["ticker"] == "AAPL"
    inputs = json.loads(executive["input_json"])
    assert inputs["reports"][0]["report"] == analyst["report"]
    assert inputs["positions"] == {"AAPL": 44}
    assert detail["trade"]["quantity"] > 0

    summary = client.get("/api/demo/runs").json()[0]
    assert summary["id"] == final["id"]
    assert len(summary["agents"]) == len(detail["agents"])
    for agent in summary["agents"]:
        assert {"instructions", "model", "input_json"}.isdisjoint(agent)


def test_demo_and_live_are_kept_apart(client):
    before = client.get("/api/live/trades").json()
    finish(client, "demo", {"story": "sensible"})
    assert client.get("/api/live/trades").json() == before
    assert len(client.get("/api/demo/trades").json()) == 6


def test_reset_brings_back_the_demos_past(client):
    finish(client, "demo", {"story": "sensible"})
    assert client.post("/api/demo/reset", headers=OURS).status_code == 204
    assert len(client.get("/api/demo/trades").json()) == 5
    assert client.post("/api/live/reset", headers=OURS).status_code in (404, 405)


def test_live_run_must_be_confirmed(client, live):
    refused = client.post("/api/live/runs", json={}, headers=OURS)
    assert refused.status_code == 400
    assert live.runs == 0
    finish(client, "live", {"accept_cost": True})
    assert live.runs == 1


def test_live_run_needs_its_settings(client, live):
    live.state = Readiness(ready=False, missing=("TIINGO_API_KEY",))
    refused = client.post("/api/live/runs", json={"accept_cost": True}, headers=OURS)
    assert refused.status_code == 409
    assert "TIINGO_API_KEY" in refused.json()["detail"]
    assert live.runs == 0


def test_one_run_at_a_time(client, demo, monkeypatch):
    go = threading.Event()
    original = Demo.run

    def slow(self, publish, story):
        def wait(record):
            publish(record)
            go.wait(10)

        original(self, wait, story)

    monkeypatch.setattr(Demo, "run", slow)
    first = client.post("/api/demo/runs", json={}, headers=OURS)
    try:
        assert first.status_code == 202
        assert client.get("/api/status").json()["active_run"]["id"] == first.json()["id"]
        assert client.post("/api/demo/runs", json={}, headers=OURS).status_code == 409
        assert client.post("/api/demo/reset", headers=OURS).status_code == 409
    finally:
        go.set()
    client.get(f"/api/demo/runs/{first.json()['id']}/stream")


def test_other_websites_are_kept_out(client):
    # Without our header, which browsers don't let another site send.
    assert client.post("/api/demo/runs", json={}).status_code == 403
    # A site that points its own name at this computer.
    assert client.get("/api/status", headers={"Host": "evil.example:8321"}).status_code == 403
    assert client.get("/api/status", headers={"Host": "localhost:8321"}).status_code == 200


def test_there_is_no_way_to_trade_or_change_a_limit(client):
    routes = client.app.routes
    writes = {
        (route.path, method)
        for route in routes
        for method in getattr(route, "methods", None) or ()
        if method not in ("GET", "HEAD")
    }
    assert writes == {("/api/{mode}/runs", "POST"), ("/api/demo/reset", "POST")}


def test_keys_never_leave(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    secrets = {
        "ANTHROPIC_API_KEY": "sk-secret-1",
        "TIINGO_API_KEY": "secret-2",
        "SEC_CONTACT": "Jane secret-3@example.com",
    }
    for name, value in secrets.items():
        monkeypatch.setenv(name, value)
    with TestClient(server.create_app(Demo(pause=0)), base_url="http://127.0.0.1") as client:
        for path in ("status", "agents", "live/portfolio", "live/runs", "live/risk"):
            response = client.get(f"/api/{path}")
            assert response.status_code == 200
            assert "secret" not in response.text
        assert client.get("/api/status").json()["workspaces"][1]["ready"]


def test_limits_come_from_the_risk_code(client):
    limits = {limit["id"]: limit for limit in client.get("/api/demo/risk").json()}
    assert limits["trade_size"]["limit"] == 0.05
    assert limits["position_size"]["limit"] == 0.1
    assert 0 < limits["position_size"]["current"] < 0.1


def test_unknown_addresses(client):
    assert client.get("/api/demo/runs/nope").status_code == 404
    assert client.get("/api/nope").status_code == 404
    assert client.get("/api/other/runs").status_code == 422
    page = client.get("/demo/agents")
    assert page.status_code == 200
    assert '<div id="root">' in page.text


def test_built_interface_matches_its_source():
    """If this fails, run `npm run build` in frontend/ and commit the result."""
    frontend = ROOT / "frontend"
    files = [frontend / n for n in ("index.html", "package-lock.json", "vite.config.ts")]
    for folder in ("public", "src"):
        files += [path for path in (frontend / folder).rglob("*") if path.is_file()]
    digest = hashlib.sha256()
    for name in sorted(path.relative_to(frontend).as_posix() for path in files):
        digest.update(name.encode() + b"\0" + (frontend / name).read_bytes() + b"\0")
    assert (server.STATIC / "source.sha256").read_text().strip() == digest.hexdigest()


def test_a_ledger_from_before_the_interface_still_opens(tmp_path):
    from mockingbull.ledger import Ledger

    path = tmp_path / "paper.db"
    old = sqlite3.connect(path)
    old.executescript(
        """
        CREATE TABLE account (id INTEGER PRIMARY KEY, starting_cash TEXT NOT NULL);
        CREATE TABLE trades (id INTEGER PRIMARY KEY, trade_date TEXT NOT NULL,
            ticker TEXT NOT NULL, side TEXT NOT NULL, quantity INTEGER NOT NULL,
            price TEXT NOT NULL, rationale TEXT NOT NULL);
        INSERT INTO account VALUES (1, '100000');
        INSERT INTO trades VALUES (1, '2026-01-05', 'AAPL', 'buy', 10, '200.00', 'x');
        """
    )
    old.close()
    ledger = Ledger(path)
    (trade,) = ledger.trades()
    assert (trade.quantity, trade.created_at) == (10, None)
    assert ledger.portfolio().positions == {"AAPL": 10}
    ledger.close()
