import sys

import pytest
from yt_dlp.utils import DownloadError

from cratedig import cli


def test_error_de_descarga_sin_traceback(monkeypatch, capsys):
    def falla(url):
        raise DownloadError(
            "ERROR: [generic] algo: HTTP Error 429: Too many requests (caused by <HTTPError 429>)"
        )

    monkeypatch.setattr(cli, "obtener_titulo", falla)
    monkeypatch.setattr(sys, "argv", ["cratedig", "https://...", "samples"])

    with pytest.raises(SystemExit) as exc:
        cli.main()

    # sys.exit(str) sale con código 1 y pinta el mensaje en stderr
    assert exc.value.code == "error: [generic] algo: HTTP Error 429: Too many requests"
