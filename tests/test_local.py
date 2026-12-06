import numpy as np
import pytest
import soundfile as sf

from cratedig import cli, local, proceso
from cratedig.analysis import Tonalidad
from cratedig.local import Archivo, buscar_audios, procesar_local
from cratedig.proceso import Opciones

SR = 22050


def audio(ruta, segundos=0.5):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    datos = np.random.default_rng(0).normal(0, 0.1, (int(SR * segundos), 1))
    if ruta.suffix.lower() in {".wav", ".flac"}:
        sf.write(ruta, datos, SR, format=ruta.suffix.lstrip(".").upper())
    else:
        ruta.write_bytes(b"datos")  # solo importa la extensión en los tests de recorrido
    return ruta


@pytest.fixture
def analisis(monkeypatch):
    cfg = {"bpm": 120.0, "tono": Tonalidad(9, True), "llamadas": [], "fallan": set()}

    def analizar(ruta, max_duracion=None):
        cfg["llamadas"].append((ruta, max_duracion))
        if any(f in ruta for f in cfg["fallan"]):
            raise RuntimeError("formato ilegible")
        return cfg["bpm"], cfg["tono"]

    monkeypatch.setattr(proceso, "analizar", analizar)
    return cfg


def test_recorrido_filtra_ocultos_extensiones_y_destino(tmp_path):
    fuente = tmp_path / "lib"
    for rel in ["a.wav", "b.FLAC", "c.mp3", "d.aiff", "e.ogg", "f.aif", "sub/g.wav"]:
        audio(fuente / rel)
    for rel in [".oculto.wav", "._a.wav", ".carpeta/x.wav", "nota.txt", "salida/h.wav"]:
        audio(fuente / rel)
    nombres = {a.titulo for a in buscar_audios(str(fuente), str(fuente / "salida"))}
    assert nombres == {"a.wav", "b.FLAC", "c.mp3", "d.aiff", "e.ogg", "f.aif", "sub/g.wav"}


def test_archivo_suelto(tmp_path):
    audio(tmp_path / "k.wav")
    (tmp_path / "n.txt").write_text("x")
    assert buscar_audios(str(tmp_path / "k.wav"), "d") == [Archivo(str(tmp_path / "k.wav"), "")]
    assert buscar_audios(str(tmp_path / "n.txt"), "d") == []


def test_copia_con_estructura_extension_y_sin_tocar_original(tmp_path, analisis):
    fuente = tmp_path / "lib"
    ruta = audio(fuente / "drums" / "kick.wav", 3)
    antes = ruta.read_bytes()
    destino = tmp_path / "out"
    estado, final = procesar_local(Archivo(str(ruta), "drums"), str(destino), Opciones())
    assert estado == "guardado"
    assert final == str(destino / "drums" / "kick_120BPM_Am.wav")
    assert ruta.exists() and ruta.read_bytes() == antes
    assert analisis["llamadas"][0][1] == 60.0


def test_extension_original_conservada(tmp_path, analisis):
    ruta = tmp_path / "loop.FLAC"
    sf.write(tmp_path / "x.flac", np.zeros((SR, 1)), SR)
    (tmp_path / "x.flac").rename(ruta)
    _, final = procesar_local(Archivo(str(ruta), ""), str(tmp_path / "out"), Opciones())
    assert final.endswith("loop_120BPM_Am.FLAC")


def test_one_shot_sin_bpm(tmp_path, analisis, capsys):
    analisis["bpm"] = None
    ruta = audio(tmp_path / "snare.wav")
    _, final = procesar_local(Archivo(str(ruta), ""), str(tmp_path / "out"), Opciones())
    assert final.endswith("snare_Am.wav")
    assert "no aplica" in capsys.readouterr().out
    analisis["tono"] = None
    _, final = procesar_local(Archivo(str(ruta), ""), str(tmp_path / "out2"), Opciones())
    assert final.endswith("snare.wav")


def test_one_shot_con_bpm_range_no_casca(tmp_path, analisis):
    analisis["bpm"] = None
    ruta = audio(tmp_path / "s.wav")
    opciones = Opciones(bpm_rango=(90, 180))
    _, final = procesar_local(Archivo(str(ruta), ""), str(tmp_path / "o"), opciones)
    assert final.endswith("s_Am.wav")


def test_ya_etiquetado_se_copia_sin_analizar(tmp_path, analisis):
    ruta = audio(tmp_path / "x_128BPM_Cm.wav")
    _, final = procesar_local(Archivo(str(ruta), ""), str(tmp_path / "o"), Opciones())
    assert final.endswith("x_128BPM_Cm.wav")
    assert analisis["llamadas"] == []


def test_reejecucion_salta(tmp_path, analisis, capsys):
    ruta = audio(tmp_path / "lib" / "kick.wav", 3)
    destino = str(tmp_path / "o")
    procesar_local(Archivo(str(ruta), ""), destino, Opciones())
    n = len(analisis["llamadas"])
    estado, _ = procesar_local(Archivo(str(ruta), ""), destino, Opciones())
    assert estado == "ya_estaba"
    assert len(analisis["llamadas"]) == n
    assert len(list((tmp_path / "o").iterdir())) == 1


def test_mismo_nombre_distinto_tamano_no_se_salta(tmp_path, analisis):
    destino = str(tmp_path / "o")
    a = audio(tmp_path / "a" / "kick.wav", 1)
    b = audio(tmp_path / "b" / "kick.wav", 2)
    procesar_local(Archivo(str(a), ""), destino, Opciones())
    estado, final = procesar_local(Archivo(str(b), ""), destino, Opciones())
    assert estado == "guardado" and final.endswith("kick_120BPM_Am_2.wav")


def test_prefijo_de_otro_archivo_del_mismo_tamano_no_se_salta(tmp_path, analisis):
    # "bass 2.wav" se ordena antes que "bass.wav" y pesan lo mismo: no son el mismo sample
    destino = str(tmp_path / "o")
    otro = audio(tmp_path / "lib" / "bass 2.wav", 1)
    bass = audio(tmp_path / "lib" / "bass.wav", 1)
    procesar_local(Archivo(str(otro), ""), destino, Opciones())
    estado, final = procesar_local(Archivo(str(bass), ""), destino, Opciones())
    assert estado == "guardado" and final.endswith("bass_120BPM_Am.wav")


def test_cli_fallo_no_para_el_resto(tmp_path, analisis, capsys):
    fuente = tmp_path / "lib"
    audio(fuente / "bueno1.wav")
    audio(fuente / "malo.wav")
    audio(fuente / "zeta.wav")
    analisis["fallan"] = {"malo"}
    destino = tmp_path / "o"
    with pytest.raises(SystemExit) as e:
        cli.main([str(fuente), str(destino)])
    assert e.value.code == 1
    assert sorted(p.name for p in destino.iterdir()) == [
        "bueno1_120BPM_Am.wav",
        "zeta_120BPM_Am.wav",
    ]
    cap = capsys.readouterr()
    assert "[1/3]" in cap.out
    assert "2 guardados, ⏭️ 0 ya estaban, ❌ 1 con error" in cap.out
    assert "malo.wav" in cap.err


def test_cli_destino_dentro_de_fuente_se_ignora(tmp_path, analisis):
    fuente = tmp_path / "lib"
    audio(fuente / "a.wav")
    destino = fuente / "ordenado"
    cli.main([str(fuente), str(destino)])
    cli.main([str(fuente), str(destino)])  # la segunda vez no recoge lo ya ordenado
    assert sorted(p.name for p in destino.iterdir()) == ["a_120BPM_Am.wav"]


def test_parser_no_existe(tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main([str(tmp_path / "nada"), str(tmp_path / "o")])
    assert e.value.code == 2
    assert "no existe" in capsys.readouterr().err


def test_parser_start_con_local(tmp_path, capsys):
    audio(tmp_path / "a.wav")
    with pytest.raises(SystemExit):
        cli.main(["--start", "1", str(tmp_path / "a.wav"), str(tmp_path / "o")])
    assert "solo funcionan con URLs" in capsys.readouterr().err


def test_parser_destino_igual_a_fuente(tmp_path, capsys):
    audio(tmp_path / "lib" / "a.wav")
    with pytest.raises(SystemExit):
        cli.main([str(tmp_path / "lib"), str(tmp_path / "lib")])
    assert "misma carpeta" in capsys.readouterr().err


def test_es_audio_ignora_ocultos():
    assert local.es_audio("A.WAV") and not local.es_audio("._A.wav")
