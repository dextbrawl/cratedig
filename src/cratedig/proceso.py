# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

import os
import shutil
from dataclasses import dataclass

from cratedig.analysis import ajustar_bpm, analizar, calcular_bpm
from cratedig.naming import nombre_con_bpm, ruta_libre
from cratedig.recorte import formatear_tiempo, recortar_wav


@dataclass(frozen=True)
class Opciones:
    tonalidad: bool = True
    camelot: bool = False
    bpm_rango: tuple[float, float] | None = None
    inicio: float | None = None
    fin: float | None = None


def procesar(ruta_wav: str, destino: str, nombre: str, opciones: Opciones) -> str:
    """Recorta, analiza y mueve el WAV a `destino` como `<nombre>_<BPM>BPM[_<tono>].wav`.

    Devuelve la ruta final. Si ya existe un archivo con ese nombre, añade `_2`, `_3`...
    """
    if opciones.inicio is not None or opciones.fin is not None:
        desde = formatear_tiempo(opciones.inicio or 0)
        hasta = formatear_tiempo(opciones.fin) if opciones.fin is not None else "final"
        print(f"✂️ Recortando {desde} → {hasta}...")
        recortar_wav(ruta_wav, opciones.inicio, opciones.fin)

    nombre_final, bpm, bpm_original, tono = _analizar(ruta_wav, nombre, ".wav", opciones)
    ruta_final = ruta_libre(destino, nombre_final)
    shutil.move(ruta_wav, ruta_final)
    _informar(bpm, bpm_original, tono, opciones, ruta_final)
    return ruta_final


def procesar_copia(
    ruta: str, carpeta: str, nombre: str, ext: str, opciones: Opciones, max_duracion: float
) -> str:
    """Analiza `ruta` (sin tocarla) y la COPIA a `carpeta` como `<nombre>_<BPM>BPM_<tono><ext>`."""
    nombre_final, bpm, bpm_original, tono = _analizar(ruta, nombre, ext, opciones, max_duracion)
    os.makedirs(carpeta, exist_ok=True)
    ruta_final = ruta_libre(carpeta, nombre_final)
    shutil.copy2(ruta, ruta_final)
    _informar(bpm, bpm_original, tono, opciones, ruta_final)
    return ruta_final


def _analizar(ruta, nombre, ext, opciones, max_duracion=None):
    """Devuelve (nombre de archivo final, bpm, bpm sin ajustar, tonalidad)."""
    extra = {} if max_duracion is None else {"max_duracion": max_duracion}
    tono = None
    if opciones.tonalidad:
        print("🥁 Analizando BPM y tonalidad...")
        bpm, tono = analizar(ruta, **extra)
    else:
        print("🥁 Analizando BPM...")
        bpm = calcular_bpm(ruta, **extra)

    bpm_original = None if bpm is None else round(bpm)
    if bpm is not None:
        if opciones.bpm_rango:
            bpm = ajustar_bpm(bpm, opciones.bpm_rango)
        bpm = round(bpm)

    clave = None
    if tono:
        clave = tono.camelot if opciones.camelot else tono.nombre
    return nombre_con_bpm(nombre, bpm, clave, ext), bpm, bpm_original, tono


def _informar(bpm, bpm_original, tono, opciones, ruta_final) -> None:
    if bpm is None:
        print("BPM: no aplica (one-shot)")
    elif bpm != bpm_original:
        minimo, maximo = opciones.bpm_rango
        print(f"BPM detectado: {bpm_original} → {bpm} (ajustado al rango {minimo:g}-{maximo:g})")
    else:
        print(f"BPM detectado: {bpm}")
    if tono:
        print(f"Tonalidad detectada: {tono.nombre} ({tono.camelot})")
    elif opciones.tonalidad:
        print("No se ha podido detectar la tonalidad (¿silencio o solo percusión?)")
    print(f"God. Guardado como: {os.path.basename(ruta_final)}")
