# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

import math

import soundfile as sf


class ErrorRecorte(ValueError):
    pass


def parse_tiempo(texto: str) -> float:
    """`"83"`, `"1:23"`, `"1:23.5"` o `"1:02:03"` → segundos."""
    partes = texto.strip().split(":")
    if not 1 <= len(partes) <= 3:
        raise ValueError(f"'{texto}' no es un tiempo válido (usa 83, 1:23 o 1:02:03)")
    try:
        valores = [float(p) for p in partes]
    except ValueError:
        raise ValueError(f"'{texto}' no es un tiempo válido (usa 83, 1:23 o 1:02:03)") from None
    # minutos y segundos por debajo de 60 si hay unidad superior (1:75 seguramente es un typo)
    malos = any(not math.isfinite(v) or v < 0 for v in valores)  # float() traga "inf" y "nan"
    if malos or any(v >= 60 for v in valores[1:]):
        raise ValueError(f"'{texto}' no es un tiempo válido (usa 83, 1:23 o 1:02:03)")
    segundos = 0.0
    for v in valores:
        segundos = segundos * 60 + v
    return segundos


def formatear_tiempo(segundos: float) -> str:
    """83.5 → `1:23.5`, 83 → `1:23`."""
    # redondear antes de partir, si no 59.999 sale como "0:60"
    minutos, s = divmod(round(segundos, 2), 60)
    # "23.50" → "23.5", "03.00" → "03" (el rstrip("0") se para en el punto)
    return f"{int(minutos)}:{f'{s:05.2f}'.rstrip('0').rstrip('.')}"


def recortar_wav(ruta_wav: str, inicio: float | None = None, fin: float | None = None) -> None:
    """Recorta el WAV en el sitio, exacto a la muestra. `None` = desde el principio / hasta el final."""
    info = sf.info(ruta_wav)
    duracion = info.frames / info.samplerate
    inicio = inicio or 0.0
    fin = duracion if fin is None else min(fin, duracion)

    if inicio < 0:
        raise ErrorRecorte("el inicio no puede ser negativo")
    if inicio >= duracion:
        raise ErrorRecorte(
            f"el inicio ({formatear_tiempo(inicio)}) está después del final del audio "
            f"({formatear_tiempo(duracion)})"
        )
    if fin <= inicio:
        raise ErrorRecorte(
            f"el final ({formatear_tiempo(fin)}) tiene que ir después del inicio "
            f"({formatear_tiempo(inicio)})"
        )

    datos, sr = sf.read(
        ruta_wav,
        start=round(inicio * info.samplerate),
        stop=round(fin * info.samplerate),
        always_2d=True,
    )
    sf.write(ruta_wav, datos, sr, subtype=info.subtype)
