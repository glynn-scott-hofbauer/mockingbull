import sys

from mockingbull.cli import main


def test_demo_runs_offline(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["mockingbull", "demo"])
    main()
    out = capsys.readouterr().out
    assert "made-up data" in out
    assert out.count("APPROVED") == 1
    assert out.count("REJECTED") == 1
    assert out.count("FAILED") == 1
    assert "cited facts it never saw: AAPL:revenue:Y3" in out
    assert "$96,000.00" in out  # only the first scenario traded
