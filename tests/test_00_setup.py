import pytest

from loglens.backend import load_native


def test_native_module_answers():
    native = load_native()
    if native is None:
        pytest.skip("loglens._native is not built")
    assert native.ping() == "pong"
