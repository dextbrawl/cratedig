# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

"""Si una descarga falla, mira si hay un yt-dlp más nuevo y ofrece actualizar cratedig."""

import json
import os
import shutil
import subprocess
import sys
import urllib.request

from yt_dlp.version import __version__ as VERSION_YT_DLP

URL_PYPI = "https://pypi.org/pypi/yt-dlp/json"
COMANDO = ["uv", "tool", "upgrade", "cratedig"]


def _version(texto: str) -> tuple[int, ...]:
    """`"2026.12.06"` → `(2026, 12, 6)`; las partes raras se ignoran."""
    return tuple(int(p) for p in texto.split(".") if p.isdigit())


def version_nueva(timeout: float = 3.0) -> str | None:
    """Última versión de yt-dlp en PyPI si es más nueva que la instalada; si no (o sin red), None."""
    try:
        with urllib.request.urlopen(URL_PYPI, timeout=timeout) as r:
            ultima = json.load(r)["info"]["version"]
    except (OSError, ValueError, KeyError, TypeError):  # sin red, timeout, JSON raro...
        return None
    return ultima if _version(ultima) > _version(VERSION_YT_DLP) else None


def instalado_con_uv_tool() -> bool:
    """¿Este Python es el entorno de `uv tool install cratedig`?"""
    if not shutil.which("uv"):
        return False
    try:
        dir_tools = subprocess.run(
            ["uv", "tool", "dir"], capture_output=True, text=True, timeout=10, check=True
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return False
    return bool(dir_tools) and os.path.realpath(os.path.dirname(sys.prefix)) == os.path.realpath(
        dir_tools
    )


def ofrecer(preguntar: bool) -> bool:
    """Tras un error de descarga: si hay yt-dlp nuevo, ofrece actualizar.

    Devuelve True si se ha actualizado (hay que relanzar el comando). Sin versión nueva no dice
    nada. Con `preguntar=False` (-y) o si no se instaló con `uv tool`, solo enseña el comando.
    """
    nueva = version_nueva()
    if not nueva:
        return False
    comando = " ".join(COMANDO)
    if not preguntar or not sys.stdin.isatty() or not instalado_con_uv_tool():
        print(
            f"💡 Hay una versión nueva del descargador ({VERSION_YT_DLP} → {nueva}) "
            f"y puede que arregle esto. Para actualizar: {comando}",
            file=sys.stderr,
        )
        return False
    try:
        respuesta = input(
            "💡 Hay una versión nueva del descargador y puede que arregle esto. "
            "¿Actualizo ahora? [S/n] "
        )
    except EOFError:
        return False
    if respuesta.strip().lower() not in ("", "s", "si", "sí", "y", "yes"):
        return False
    print(f"⬆️ Actualizando ({comando})...")
    if subprocess.run(COMANDO, check=False).returncode != 0:
        print(f"No se ha podido actualizar. Prueba a mano: {comando}", file=sys.stderr)
        return False
    return True
