# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

import os
import re

# lo que no vale en nombres de archivo en macOS/Windows/Linux, más caracteres de control
_PROHIBIDOS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def limpiar_nombre(nombre: str, fallback: str = "audio") -> str:
    """Quita caracteres prohibidos y evita nombres vacíos u ocultos (tipo `.webm.wav`)."""
    nombre = _PROHIBIDOS.sub("_", nombre).strip()
    nombre = nombre.lstrip(".").strip()
    return nombre or fallback


def nombre_con_bpm(
    nombre: str, bpm: int | None, tonalidad: str | None = None, ext: str = ".wav"
) -> str:
    """`fufunk_120BPM_Am.wav`; sin BPM `fufunk_Am.wav`; sin nada `fufunk.wav`."""
    partes = [nombre]
    if bpm is not None:
        partes.append(f"{bpm}BPM")
    if tonalidad:
        partes.append(tonalidad)
    return "_".join(partes) + ext


def ruta_libre(carpeta: str, nombre_archivo: str) -> str:
    """Ruta en `carpeta` que no pisa nada: `x.wav`, y si existe `x_2.wav`, `x_3.wav`..."""
    base, ext = os.path.splitext(nombre_archivo)
    ruta = os.path.join(carpeta, nombre_archivo)
    n = 2
    while os.path.exists(ruta):
        ruta = os.path.join(carpeta, f"{base}_{n}{ext}")
        n += 1
    return ruta
