from types import SimpleNamespace

import pytest

from loglens import backend
from loglens.errors import NotMigratedError


@pytest.fixture
def partial_native(monkeypatch):
    native = SimpleNamespace(levenshtein=lambda a, b: 0)
    monkeypatch.setattr(backend, "load_native", lambda: native)
    return native


def test_auto_prefers_rust_and_falls_back_to_python(partial_native, monkeypatch):
    monkeypatch.delenv("LOGLENS_BACKEND", raising=False)
    assert backend.resolve("levenshtein") is partial_native.levenshtein
    assert backend.resolve("percentiles") is backend.PYTHON["percentiles"]


def test_python_mode_ignores_rust(partial_native, monkeypatch):
    monkeypatch.setenv("LOGLENS_BACKEND", "python")
    assert backend.resolve("levenshtein") is backend.PYTHON["levenshtein"]


def test_rust_mode_requires_a_migrated_function(partial_native, monkeypatch):
    monkeypatch.setenv("LOGLENS_BACKEND", "rust")
    assert backend.resolve("levenshtein") is partial_native.levenshtein
    with pytest.raises(NotMigratedError, match="percentiles"):
        backend.resolve("percentiles")


def test_unknown_mode(monkeypatch):
    monkeypatch.setenv("LOGLENS_BACKEND", "ruby")
    with pytest.raises(ValueError, match="ruby"):
        backend.resolve("levenshtein")
