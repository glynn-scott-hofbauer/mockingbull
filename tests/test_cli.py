import sys

from mockingbull.cli import main


def test_demo_runs_offline(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["mockingbull", "demo"])
    main()
    out = capsys.readouterr().out
    assert "made-up price" in out
    assert out.count("APPROVED") == 1
    assert out.count("REJECTED") == 2
    assert "$96,000.00" in out
