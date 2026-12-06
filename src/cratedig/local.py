# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

"""Fuentes locales: archivos y carpetas de audio que se copian (nunca se tocan) al destino."""

import os
import re
import shutil
from dataclasses import dataclass

from cratedig.naming import limpiar_nombre, ruta_libre
from cratedig.proceso import Opciones, procesar_copia

EXTENSIONES = {".wav", ".aif", ".aiff", ".flac", ".mp3", ".ogg"}
MAX_DURACION_ANALISIS = 60.0  # segundos que se analizan como mucho en local
_ETIQUETA_BPM = re.compile(r"_\d+BPM", re.IGNORECASE)


@dataclass(frozen=True)
class Archivo:
    ruta: str  # ruta del original
    subcarpeta: str  # carpeta relativa a la fuente ("" = raíz del destino)

    @property
    def titulo(self) -> str:
        return os.path.join(self.subcarpeta, os.path.basename(self.ruta))


def es_audio(nombre: str) -> bool:
    return not nombre.startswith(".") and os.path.splitext(nombre)[1].lower() in EXTENSIONES


def _dentro_de(ruta: str, carpeta: str) -> bool:
    ruta, carpeta = os.path.realpath(ruta), os.path.realpath(carpeta)
    return ruta == carpeta or ruta.startswith(carpeta + os.sep)


def buscar_audios(fuente: str, destino: str) -> list[Archivo]:
    """Audios de una fuente (archivo o carpeta, recursivo), ordenados.

    Ignora ocultos (`.x`, `._x.wav`), carpetas ocultas y todo lo que esté dentro de `destino`.
    """
    if os.path.isfile(fuente):
        return [Archivo(fuente, "")] if es_audio(os.path.basename(fuente)) else []
    encontrados: list[Archivo] = []
    for raiz, carpetas, archivos in os.walk(fuente):
        carpetas[:] = sorted(
            c
            for c in carpetas
            if not c.startswith(".") and not _dentro_de(os.path.join(raiz, c), destino)
        )
        for nombre in sorted(archivos):
            if es_audio(nombre):
                rel = os.path.relpath(raiz, fuente)
                encontrados.append(Archivo(os.path.join(raiz, nombre), "" if rel == "." else rel))
    return encontrados


def _ya_ordenado(archivo: Archivo, carpeta: str, stem: str, ext: str) -> bool:
    """¿Hay ya en `carpeta` una copia de este archivo? Mismo tamaño y mismo nombre, como mucho
    con las etiquetas que pone cratedig (`_120BPM`, `_Am`/`_8A`, `_2`...)."""
    if not os.path.isdir(carpeta):
        return False
    patron = re.compile(
        re.escape(stem) + r"(_\d+BPM)?(_[A-G]#?m?|_\d{1,2}[AB])?(_\d+)?" + re.escape(ext),
        re.IGNORECASE,
    )
    tamano = os.path.getsize(archivo.ruta)
    for nombre in os.listdir(carpeta):
        if patron.fullmatch(nombre):
            ruta = os.path.join(carpeta, nombre)
            if os.path.isfile(ruta) and os.path.getsize(ruta) == tamano:
                return True
    return False


def procesar_local(archivo: Archivo, destino: str, opciones: Opciones) -> tuple[str, str | None]:
    """Copia (y etiqueta) un audio local. Devuelve ("guardado" | "ya_estaba", ruta final)."""
    base = os.path.basename(archivo.ruta)
    stem, ext = os.path.splitext(base)
    carpeta = os.path.join(destino, archivo.subcarpeta)

    if _ya_ordenado(archivo, carpeta, limpiar_nombre(stem), ext):
        print("⏭️ Ya estaba ordenado")
        return "ya_estaba", None

    if _ETIQUETA_BPM.search(stem):
        os.makedirs(carpeta, exist_ok=True)
        ruta = ruta_libre(carpeta, base)
        shutil.copy2(archivo.ruta, ruta)
        print(f"Ya lleva etiqueta, copiado tal cual: {base}")
        return "guardado", ruta

    ruta = procesar_copia(
        archivo.ruta, carpeta, limpiar_nombre(stem), ext, opciones, MAX_DURACION_ANALISIS
    )
    return "guardado", ruta
