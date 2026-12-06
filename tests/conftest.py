import pytest

from cratedig import actualizar


@pytest.fixture(autouse=True)
def sin_pypi(monkeypatch):
    """Ningún test consulta PyPI: por defecto no hay yt-dlp nuevo."""
    monkeypatch.setattr(actualizar, "version_nueva", lambda timeout=3.0: None)
