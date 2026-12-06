import numpy as np
import pytest
import soundfile as sf

from cratedig import proceso
from cratedig.analysis import Tonalidad
from cratedig.proceso import Opciones, procesar

SR = 22050


@pytest.fixture
def entorno(monkeypatch, tmp_path):
    """Analizadores falsos y un WAV de 4 s. `llamadas` cuenta quién se ha usado."""
    llamadas = {"analizar": 0, "calcular_bpm": 0}
    cfg = {"bpm": 120.0, "tono": Tonalidad(9, True)}

    def analizar(ruta):
        llamadas["analizar"] += 1
        return cfg["bpm"], cfg["tono"]

    def calcular_bpm(ruta):
        llamadas["calcular_bpm"] += 1
        return cfg["bpm"]

    monkeypatch.setattr(proceso, "analizar", analizar)
    monkeypatch.setattr(proceso, "calcular_bpm", calcular_bpm)

    origen = tmp_path / "origen"
    origen.mkdir()
    wav = origen / "audio.wav"
    sf.write(wav, np.zeros((SR * 4, 1)), SR)
    destino = tmp_path / "destino"
    destino.mkdir()
    return wav, destino, llamadas, cfg


def test_nombre_con_bpm_y_tonalidad_clasica(entorno):
    wav, destino, _, _ = entorno
    ruta = procesar(str(wav), str(destino), "fufunk", Opciones())
    assert ruta == str(destino / "fufunk_120BPM_Am.wav")


def test_nombre_con_camelot(entorno):
    wav, destino, _, _ = entorno
    ruta = procesar(str(wav), str(destino), "fufunk", Opciones(camelot=True))
    assert ruta == str(destino / "fufunk_120BPM_8A.wav")


def test_sin_tonalidad_solo_calcula_bpm(entorno):
    wav, destino, llamadas, _ = entorno
    ruta = procesar(str(wav), str(destino), "fufunk", Opciones(tonalidad=False))
    assert ruta == str(destino / "fufunk_120BPM.wav")
    assert llamadas == {"analizar": 0, "calcular_bpm": 1}


def test_bpm_rango_ajusta_e_imprime(entorno, capsys):
    wav, destino, _, cfg = entorno
    cfg["bpm"] = 161.5
    ruta = procesar(str(wav), str(destino), "x", Opciones(bpm_rango=(60, 120)))
    assert ruta.endswith("x_81BPM_Am.wav")
    out = capsys.readouterr().out
    assert "162 → 81" in out
    assert "60-120" in out


def test_bpm_en_rango_no_imprime_ajuste(entorno, capsys):
    wav, destino, _, _ = entorno
    procesar(str(wav), str(destino), "x", Opciones(bpm_rango=(90, 180)))
    assert "ajustado" not in capsys.readouterr().out


def test_tonalidad_none_sin_sufijo_y_con_aviso(entorno, capsys):
    wav, destino, _, cfg = entorno
    cfg["tono"] = None
    ruta = procesar(str(wav), str(destino), "x", Opciones())
    assert ruta == str(destino / "x_120BPM.wav")
    assert "No se ha podido detectar la tonalidad" in capsys.readouterr().out


def test_sin_tonalidad_no_avisa_de_tonalidad(entorno, capsys):
    wav, destino, _, _ = entorno
    procesar(str(wav), str(destino), "x", Opciones(tonalidad=False))
    assert "tonalidad" not in capsys.readouterr().out


def test_el_archivo_se_mueve_al_destino(entorno):
    wav, destino, _, _ = entorno
    ruta = procesar(str(wav), str(destino), "x", Opciones())
    assert not wav.exists()
    assert sf.info(ruta).frames == SR * 4


def test_colision_de_nombres(entorno):
    wav, destino, _, _ = entorno
    (destino / "x_120BPM_Am.wav").write_bytes(b"previo")
    ruta = procesar(str(wav), str(destino), "x", Opciones())
    assert ruta == str(destino / "x_120BPM_Am_2.wav")
    assert (destino / "x_120BPM_Am.wav").read_bytes() == b"previo"


def test_recorte_con_inicio_y_fin(entorno, capsys):
    wav, destino, _, _ = entorno
    ruta = procesar(str(wav), str(destino), "x", Opciones(inicio=1.0, fin=3.0))
    assert sf.info(ruta).frames == 2 * SR
    assert "Recortando 0:01 → 0:03" in capsys.readouterr().out


def test_recorte_solo_inicio(entorno):
    wav, destino, _, _ = entorno
    ruta = procesar(str(wav), str(destino), "x", Opciones(inicio=1.0))
    assert sf.info(ruta).frames == 3 * SR


def test_recorte_solo_fin(entorno, capsys):
    wav, destino, _, _ = entorno
    ruta = procesar(str(wav), str(destino), "x", Opciones(fin=1.0))
    assert sf.info(ruta).frames == SR
    assert "0:00 → 0:01" in capsys.readouterr().out


def test_sin_recorte_no_toca_la_duracion(entorno, capsys):
    wav, destino, _, _ = entorno
    ruta = procesar(str(wav), str(destino), "x", Opciones())
    assert sf.info(ruta).frames == SR * 4
    assert "Recortando" not in capsys.readouterr().out
