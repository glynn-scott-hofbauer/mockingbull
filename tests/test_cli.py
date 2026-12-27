import sys

import pytest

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


@pytest.fixture
def no_credentials(monkeypatch, tmp_path):
    """Hide the developer's own key, .env and saved sign-in."""
    anthropic_names = ("API_KEY", "AUTH_TOKEN", "PROFILE", "CONFIG_DIR")
    for name in (
        "MOCKINGBULL_MODEL",
        "SEC_CONTACT",
        "TIINGO_API_KEY",
        *(f"ANTHROPIC_{n}" for n in anthropic_names),
    ):
        # Set, then delete, so that anything .env loads is also undone afterwards.
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["mockingbull", "run"])


def test_live_run_without_a_key_explains_what_to_do(no_credentials):
    with pytest.raises(SystemExit) as exit_info:
        main()
    for name in ("ANTHROPIC_API_KEY", "SEC_CONTACT", "TIINGO_API_KEY", ".env.example"):
        assert name in exit_info.value.code


def test_live_run_names_only_what_is_missing(no_credentials, tmp_path):
    (tmp_path / ".env").write_text(
        "ANTHROPIC_API_KEY=test\nTIINGO_API_KEY=test\nSEC_CONTACT=Jane Doe\n"
    )
    with pytest.raises(
        SystemExit, match=r"Missing from .env: SEC_CONTACT \(with an email address\)\."
    ):
        main()


def test_live_run_with_a_broken_sign_in_explains_what_to_do(no_credentials, monkeypatch, tmp_path):
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path / "missing"))
    with pytest.raises(SystemExit, match="saved Claude sign-in is unusable"):
        main()


def test_live_run_reads_the_env_file_and_reports_failure(no_credentials, tmp_path, capsys):
    """The network is blocked, so this gets as far as the first request."""
    (tmp_path / ".env").write_text(
        "ANTHROPIC_API_KEY=test\nTIINGO_API_KEY=test\nSEC_CONTACT=test@example.com\n"
        "MOCKINGBULL_MODEL=some-model\n"
    )
    with pytest.raises(SystemExit) as exit_info:
        main()
    assert exit_info.value.code == 1
    out = capsys.readouterr().out
    assert "Using some-model" in out
    assert "apple_sme: FAILED" in out
