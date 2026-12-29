from collections.abc import Callable
from typing import Any

import pytest

from loglens.backend import resolve
from loglens.errors import NotMigratedError


@pytest.fixture(params=["python", "rust"])
def implementation(request: pytest.FixtureRequest) -> Callable[[str], Any]:
    """Donne accès à un backend ; le test est ignoré si l'élément n'est pas encore migré."""

    def get(name: str) -> Any:
        try:
            return resolve(name, request.param)
        except NotMigratedError as error:
            pytest.skip(str(error))

    return get
