import os
import shutil

import yt_dlp
from yt_dlp.utils import DownloadError

from cratedig.analysis import ajustar_bpm, analizar, calcular_bpm
from cratedig.naming import nombre_con_bpm
from cratedig.recorte import formatear_tiempo, recortar_wav


# Logger pa quitar el ruido de yt-dlp
class Logger:
    def debug(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        # el error llega como DownloadError y lo pinta la CLI
        pass


def _ejecutar(ydl_opts: dict, accion):
    """Corre yt-dlp convirtiendo sus fallos internos en DownloadError con una pista útil.

    Cuando una web cambia, el extractor de yt-dlp revienta con excepciones random
    (HTMLParseError, KeyError...) en vez de DownloadError. Casi siempre se arregla actualizando.
    """
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return accion(ydl)
    except DownloadError:
        raise
    except Exception as e:
        raise DownloadError(
            f"yt-dlp ha fallado por dentro ({type(e).__name__}: {e}). "
            "Prueba a actualizarlo: uv lock --upgrade-package yt-dlp && uv sync"
        ) from e


def obtener_titulo(url: str) -> str:
    ydl_opts = {"quiet": True, "logger": Logger()}
    info = _ejecutar(ydl_opts, lambda ydl: ydl.extract_info(url, download=False))
    return info.get("title", "audio")


def descargar_wav(
    url: str,
    output_path: str,
    nombre_archivo: str,
    tonalidad: bool = True,
    camelot: bool = False,
    bpm_rango: tuple[float, float] | None = None,
    inicio: float | None = None,
    fin: float | None = None,
) -> str:
    os.makedirs(output_path, exist_ok=True)

    print("🎵 Descargando...")

    ruta_base = os.path.join(output_path, nombre_archivo)
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": ruta_base + ".%(ext)s",
        "quiet": True,
        "logger": Logger(),
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "wav"}],
    }
    _ejecutar(ydl_opts, lambda ydl: ydl.download([url]))

    ruta_wav = ruta_base + ".wav"

    if inicio is not None or fin is not None:
        desde = formatear_tiempo(inicio or 0)
        hasta = formatear_tiempo(fin) if fin is not None else "final"
        print(f"✂️  Recortando {desde} → {hasta}...")
        try:
            recortar_wav(ruta_wav, inicio, fin)
        except Exception:
            os.remove(ruta_wav)  # que no quede el WAV entero a medias
            raise

    clave = None
    if tonalidad:
        print("🥁 Analizando BPM y tonalidad...")
        bpm, tono = analizar(ruta_wav)
        if tono:
            clave = tono.camelot if camelot else tono.nombre
    else:
        print("🥁 Analizando BPM...")
        bpm = calcular_bpm(ruta_wav)

    bpm_original = round(bpm)
    if bpm_rango:
        bpm = ajustar_bpm(bpm, bpm_rango)
    bpm = round(bpm)

    nuevo_nombre = nombre_con_bpm(nombre_archivo, bpm, clave)
    ruta_nueva = os.path.join(output_path, nuevo_nombre)
    shutil.move(ruta_wav, ruta_nueva)

    if bpm != bpm_original:
        minimo, maximo = bpm_rango
        print(f"BPM detectado: {bpm_original} → {bpm} (ajustado al rango {minimo:g}-{maximo:g})")
    else:
        print(f"BPM detectado: {bpm}")
    if clave:
        print(f"Tonalidad detectada: {tono.nombre} ({tono.camelot})")
    elif tonalidad:
        print("No se ha podido detectar la tonalidad (¿silencio o solo percusión?)")
    print(f"God. Guardado como: {nuevo_nombre}")
    return ruta_nueva
