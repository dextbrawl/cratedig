# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

import librosa
import numpy as np

# un golpe suelto (one-shot) no tiene tempo: por debajo de esto o con menos beats, BPM = None
DURACION_MIN_BPM = 2.0
BEATS_MIN_BPM = 4

NOTAS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Perfiles de Krumhansl-Kessler (peso de cada grado de la escala, empezando en la tónica)
PERFIL_MAYOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
PERFIL_MENOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


@dataclass(frozen=True)
class Tonalidad:
    tonica: int  # 0 = C, 1 = C#, ..., 11 = B
    menor: bool

    @property
    def nombre(self) -> str:
        """Notación clásica: `Am`, `F#`, `C#m`..."""
        return NOTAS[self.tonica] + ("m" if self.menor else "")

    @property
    def camelot(self) -> str:
        """Notación Camelot: `8A` (Am), `8B` (C)..."""
        # en mayor cada quinta suma 1 a la rueda y C cae en el 8;
        # una menor comparte número con su relativa mayor (3 semitonos arriba)
        tonica_mayor = (self.tonica + 3) % 12 if self.menor else self.tonica
        numero = (7 * tonica_mayor + 7) % 12 + 1
        return f"{numero}{'A' if self.menor else 'B'}"


def estimar_tonalidad(chroma: np.ndarray) -> Tonalidad | None:
    """Krumhansl-Schmuckler: correlaciona el chroma medio (12 valores) con los 24 perfiles.

    Devuelve None si el chroma es plano (silencio, ruido puro): no hay tonalidad que estimar.
    """
    chroma = np.asarray(chroma, dtype=float)
    if not np.all(np.isfinite(chroma)) or np.ptp(chroma) < 1e-6:
        return None
    mejor, mejor_r = Tonalidad(0, False), -np.inf
    for tonica in range(12):
        for menor, perfil in ((False, PERFIL_MAYOR), (True, PERFIL_MENOR)):
            r = np.corrcoef(chroma, np.roll(perfil, tonica))[0, 1]
            if r > mejor_r:
                mejor, mejor_r = Tonalidad(tonica, menor), r
    return mejor


def ajustar_bpm(bpm: float, rango: tuple[float, float]) -> float:
    """Multiplica/divide por 2 hasta que el BPM cae en `rango` (arregla el típico 80 vs 160).

    Si el rango es más estrecho que una octava puede que ningún múltiplo caiga dentro:
    entonces se queda con el que más se acerque.
    """
    minimo, maximo = rango
    if bpm <= 0:
        return bpm
    while bpm > maximo:
        bpm /= 2
    while bpm < minimo:
        bpm *= 2
    if bpm > maximo and bpm - maximo > minimo - bpm / 2:
        bpm /= 2
    return bpm


def _bpm(y: np.ndarray, sr: int) -> float | None:
    """BPM, o None si el audio es un one-shot (muy corto o con menos de 4 beats)."""
    if len(y) / sr < DURACION_MIN_BPM:
        return None
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
    if len(beats) < BEATS_MIN_BPM:
        return None
    # librosa >=0.10 devuelve array, versiones viejas un float
    return float(np.atleast_1d(tempo)[0])


def _tonalidad(y: np.ndarray, sr: int) -> Tonalidad | None:
    # solo la parte armónica, pa que la batería no ensucie el chroma
    armonico = librosa.effects.harmonic(y)
    chroma = librosa.feature.chroma_cqt(y=armonico, sr=sr)
    return estimar_tonalidad(chroma.mean(axis=1))


def analizar(ruta: str, max_duracion: float | None = None) -> tuple[float | None, Tonalidad | None]:
    """Carga el audio una vez y devuelve (BPM sin redondear o None, tonalidad).

    `max_duracion` (segundos) limita cuánto audio se analiza.
    """
    with _sin_avisos():
        y, sr = librosa.load(ruta, sr=None, duration=max_duracion)
        return _bpm(y, sr), _tonalidad(y, sr)


def calcular_bpm(ruta: str, max_duracion: float | None = None) -> float | None:
    with _sin_avisos():
        y, sr = librosa.load(ruta, sr=None, duration=max_duracion)
        return _bpm(y, sr)


@contextmanager
def _sin_avisos() -> Iterator[None]:
    """librosa avisa por consola con audios cortos (`n_fft too large`...): ruido para el usuario."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        yield
