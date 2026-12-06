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

    tono = None
    if opciones.tonalidad:
        print("🥁 Analizando BPM y tonalidad...")
        bpm, tono = analizar(ruta_wav)
    else:
        print("🥁 Analizando BPM...")
        bpm = calcular_bpm(ruta_wav)

    bpm_original = round(bpm)
    if opciones.bpm_rango:
        bpm = ajustar_bpm(bpm, opciones.bpm_rango)
    bpm = round(bpm)

    clave = None
    if tono:
        clave = tono.camelot if opciones.camelot else tono.nombre

    ruta_final = ruta_libre(destino, nombre_con_bpm(nombre, bpm, clave))
    shutil.move(ruta_wav, ruta_final)

    if bpm != bpm_original:
        minimo, maximo = opciones.bpm_rango
        print(f"BPM detectado: {bpm_original} → {bpm} (ajustado al rango {minimo:g}-{maximo:g})")
    else:
        print(f"BPM detectado: {bpm}")
    if tono:
        print(f"Tonalidad detectada: {tono.nombre} ({tono.camelot})")
    elif opciones.tonalidad:
        print("No se ha podido detectar la tonalidad (¿silencio o solo percusión?)")
    print(f"God. Guardado como: {os.path.basename(ruta_final)}")
    return ruta_final
