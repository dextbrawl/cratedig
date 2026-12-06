# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

import os
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

import imageio_ffmpeg
import yt_dlp
from yt_dlp.utils import DownloadError


# Logger pa quitar el ruido de yt-dlp
class Logger:
    def debug(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        # el error llega como DownloadError y lo pinta la CLI
        pass


@dataclass(frozen=True)
class Entrada:
    url: str
    titulo: str


def _ejecutar(ydl_opts: dict, accion):
    """Corre yt-dlp convirtiendo sus fallos internos en DownloadError con una pista útil.

    Cuando una web cambia, el extractor de yt-dlp revienta con excepciones random
    (HTMLParseError, KeyError...) en vez de DownloadError. Casi siempre se arregla actualizando.
    """
    opts = {"quiet": True, "logger": Logger(), "noplaylist": True, **ydl_opts}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            return accion(ydl)
    except DownloadError:
        raise
    except Exception as e:
        raise DownloadError(
            f"yt-dlp ha fallado por dentro ({type(e).__name__}: {e}). "
            "Prueba a actualizarlo: uv lock --upgrade-package yt-dlp && uv sync"
        ) from e


def expandir(url: str) -> list[Entrada]:
    """Una URL → sus pistas: una sola, o todas si es una playlist.

    Un vídeo con `&list=` en la URL cuenta como vídeo suelto (`noplaylist`); solo los enlaces
    de playlist de verdad se expanden.
    """
    info = _ejecutar(
        {"extract_flat": "in_playlist"},
        lambda ydl: ydl.extract_info(url, download=False),
    )
    if info.get("_type") != "playlist":
        return [Entrada(url, info.get("title") or "audio")]
    entradas = []
    for e in info.get("entries") or []:
        url_pista = e and (e.get("url") or e.get("webpage_url"))
        if url_pista:
            entradas.append(Entrada(url_pista, e.get("title") or "audio"))
    return entradas


def _opciones_ffmpeg() -> dict:
    """Si hay ffmpeg en el PATH se usa ese; si no, el binario estático que trae imageio-ffmpeg.

    imageio-ffmpeg no trae ffprobe, pero a yt-dlp le da igual: sin ffprobe saca el códec
    con `ffmpeg -i`.
    """
    if shutil.which("ffmpeg"):
        return {}
    return {"ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe()}


@contextmanager
def wav_temporal(url: str, destino: str) -> Iterator[str]:
    """Descarga el audio como WAV en una carpeta temporal dentro de `destino`.

    Al salir del `with` la carpeta se borra con lo que quede dentro, así que el que use el WAV
    tiene que moverlo fuera. Pase lo que pase (error, Ctrl+C) no quedan restos a medias, y un
    `.wav` que ya tuvieras en `destino` nunca se confunde con la descarga.
    """
    os.makedirs(destino, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".cratedig-", dir=destino)
    try:
        print("🎵 Descargando...")
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(tmp, "audio.%(ext)s"),
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "wav"}],
            **_opciones_ffmpeg(),
        }
        _ejecutar(ydl_opts, lambda ydl: ydl.download([url]))
        yield os.path.join(tmp, "audio.wav")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
