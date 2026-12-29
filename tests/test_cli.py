import io
import json

import pytest

from loglens.cli import main


@pytest.fixture
def log_file(tmp_path):
    path = tmp_path / "logs" / "access.log"
    assert main(["generate", str(path), "--lines", "400", "--seed", "9"]) == 0
    return path


def run_json(capsys, *args):
    capsys.readouterr()
    assert main(["analyze", *args, "--json"]) == 0
    return json.loads(capsys.readouterr().out)


def test_generation_is_reproducible(log_file, tmp_path):
    other = tmp_path / "other.log"
    main(["generate", str(other), "--lines", "400", "--seed", "9"])
    assert other.read_bytes() == log_file.read_bytes()


def test_report_is_consistent(log_file, capsys):
    report = run_json(capsys, str(log_file))
    assert report["entries"] + report["rejected"] == 400
    assert sum(report["levels"].values()) == report["entries"]
    assert sum(path["count"] for path in report["paths"]) == report["entries"]
    assert set(report["levels"]) <= {"INFO", "WARNING", "ERROR", "CRITICAL"}


def test_stdin_gives_the_same_report(log_file, capsys, monkeypatch):
    expected = run_json(capsys, str(log_file))
    monkeypatch.setattr("sys.stdin", io.StringIO(log_file.read_text(encoding="utf-8")))
    assert run_json(capsys, "-") == expected


def test_text_report(log_file, capsys):
    assert main(["analyze", str(log_file)]) == 0
    assert "Entrées :" in capsys.readouterr().out


def test_empty_file(tmp_path, capsys):
    path = tmp_path / "empty.log"
    path.touch()
    assert run_json(capsys, str(path))["entries"] == 0


def test_missing_file(tmp_path, capsys):
    assert main(["analyze", str(tmp_path / "missing.log")]) == 1
    assert "missing.log" in capsys.readouterr().err
