import librosa
import numpy as np


def calcular_bpm(ruta_wav: str) -> int:
    y, sr = librosa.load(ruta_wav, sr=None)
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    # librosa >=0.10 devuelve array, versiones viejas un float
    return round(float(np.atleast_1d(tempo)[0]))
