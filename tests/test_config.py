from config import resolve_stockfish


def test_stockfish_path_prefers_configured_executable(monkeypatch, tmp_path):
    executable = tmp_path / "stockfish-test"
    executable.write_text("placeholder", encoding="utf-8")
    monkeypatch.setenv("STOCKFISH_PATH", str(executable))
    assert resolve_stockfish() == str(executable.resolve())


def test_stockfish_path_reports_missing_executable(monkeypatch):
    monkeypatch.setenv("STOCKFISH_PATH", "definitely-not-a-real-stockfish-command")
    monkeypatch.setattr("config.shutil.which", lambda _: None)
    assert resolve_stockfish() is None


def test_environment_check_can_launch_without_stockfish(monkeypatch, capsys):
    from types import SimpleNamespace
    import scripts.check_environment as checker
    import sys

    monkeypatch.setattr(checker, "resolve_stockfish", lambda: None)
    monkeypatch.setattr(checker.importlib, "import_module", lambda name: SimpleNamespace(__version__="test"))
    monkeypatch.setattr(sys, "argv", ["check_environment.py", "--allow-missing-engine"])
    assert checker.main() == 0
    assert "degraded mode" in capsys.readouterr().out


def test_environment_check_requires_stockfish_by_default(monkeypatch):
    from types import SimpleNamespace
    import scripts.check_environment as checker
    import sys

    monkeypatch.setattr(checker, "resolve_stockfish", lambda: None)
    monkeypatch.setattr(checker.importlib, "import_module", lambda name: SimpleNamespace(__version__="test"))
    monkeypatch.setattr(sys, "argv", ["check_environment.py"])
    assert checker.main() == 1
