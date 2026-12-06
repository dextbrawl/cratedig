import argparse
from contextlib import contextmanager

import pytest
from yt_dlp.utils import DownloadError

from cratedig import cli, downloader
from cratedig.downloader import Entrada


@pytest.fixture
def falso(monkeypatch, tmp_path):
    """Parchea expandir, wav_temporal y procesar. Devuelve el registro de llamadas."""
    estado = {"expandir": [], "wav": [], "procesar": [], "entradas": {}, "fallan": set()}

    def expandir(url):
        estado["expandir"].append(url)
        return estado["entradas"].get(url, [Entrada(url, "titulo de " + url.split("//")[1])])

    @contextmanager
    def wav_temporal(url, destino):
        estado["wav"].append(url)
        ruta = tmp_path / "audio.wav"
        ruta.write_bytes(b"")
        yield str(ruta)

    def procesar(ruta_wav, destino, nombre, opciones):
        if any(f in nombre for f in estado["fallan"]):
            raise DownloadError("ERROR: HTTP Error 429 (caused by <algo>)")
        estado["procesar"].append((nombre, opciones))
        return f"{destino}/{nombre}.wav"

    monkeypatch.setattr(cli, "expandir", expandir)
    monkeypatch.setattr(cli, "wav_temporal", wav_temporal)
    monkeypatch.setattr(cli, "procesar", procesar)
    return estado


def nombres(estado):
    return [n for n, _ in estado["procesar"]]


def test_varias_urls_en_orden(falso, tmp_path):
    cli.main(["-y", "https://a", "https://b", "https://c", str(tmp_path)])
    assert falso["expandir"] == ["https://a", "https://b", "https://c"]
    assert falso["wav"] == ["https://a", "https://b", "https://c"]
    assert nombres(falso) == ["titulo de a", "titulo de b", "titulo de c"]


def test_numeracion_global_con_url_suelta_y_playlist(falso, tmp_path, capsys):
    falso["entradas"]["https://lista"] = [
        Entrada("https://p1", "uno"),
        Entrada("https://p2", "dos"),
    ]
    cli.main(["-y", "https://suelta", "https://lista", str(tmp_path)])
    out = capsys.readouterr().out
    assert "[1/3] titulo de suelta" in out
    assert "[2/3] uno" in out
    assert "[3/3] dos" in out
    assert "Playlist con 2 pistas" in out
    assert "Playlist con" not in out.split("[1/3]")[1]  # se anuncia al expandir, antes de procesar


def test_varias_urls_sueltas_llevan_cabecera(falso, tmp_path, capsys):
    cli.main(["-y", "https://a", "https://b", str(tmp_path)])
    out = capsys.readouterr().out
    assert "[1/2] titulo de a" in out
    assert "[2/2] titulo de b" in out


def test_una_sola_pista_no_lleva_cabecera(falso, tmp_path, capsys):
    cli.main(["-y", "https://a", str(tmp_path)])
    assert "[1/1]" not in capsys.readouterr().out


def test_se_expande_todo_antes_de_procesar(falso, monkeypatch, tmp_path):
    orden = []
    original_expandir = cli.expandir
    original_procesar = cli.procesar
    monkeypatch.setattr(cli, "expandir", lambda u: (orden.append("e"), original_expandir(u))[1])
    monkeypatch.setattr(cli, "procesar", lambda *a: (orden.append("p"), original_procesar(*a))[1])
    cli.main(["-y", "https://a", "https://b", str(tmp_path)])
    assert orden == ["e", "e", "p", "p"]


def test_playlist_procesa_todas_y_resume(falso, tmp_path, capsys):
    falso["entradas"]["https://lista"] = [
        Entrada("https://p1", "uno"),
        Entrada("https://p2", "dos"),
        Entrada("https://p3", "tres"),
    ]
    cli.main(["-y", "https://lista", str(tmp_path)])
    assert nombres(falso) == ["uno", "dos", "tres"]
    out = capsys.readouterr().out
    assert "Playlist con 3 pistas" in out
    assert "3 guardados" in out
    assert "0 con error" in out


def test_una_pista_falla_y_las_demas_siguen(falso, tmp_path, capsys):
    falso["entradas"]["https://lista"] = [
        Entrada("https://p1", "uno"),
        Entrada("https://p2", "roto"),
        Entrada("https://p3", "tres"),
    ]
    falso["fallan"].add("roto")
    with pytest.raises(SystemExit) as exc:
        cli.main(["-y", "https://lista", str(tmp_path)])
    assert exc.value.code == 1
    assert nombres(falso) == ["uno", "tres"]
    captura = capsys.readouterr()
    assert "2 guardados" in captura.out
    assert "1 con error" in captura.out
    assert "- roto: HTTP Error 429" in captura.err
    assert "caused by" not in captura.err


def test_expandir_que_falla_cuenta_como_error_y_sigue(falso, monkeypatch, tmp_path, capsys):
    original = cli.expandir

    def expandir(url):
        if url == "https://mala":
            raise DownloadError("ERROR: no existe")
        return original(url)

    monkeypatch.setattr(cli, "expandir", expandir)
    with pytest.raises(SystemExit) as exc:
        cli.main(["-y", "https://mala", "https://buena", str(tmp_path)])
    assert exc.value.code == 1
    assert nombres(falso) == ["titulo de buena"]
    assert "error: no existe" in capsys.readouterr().err


def test_playlist_vacia_cuenta_como_error(falso, tmp_path, capsys):
    falso["entradas"]["https://vacia"] = []
    with pytest.raises(SystemExit) as exc:
        cli.main(["-y", "https://vacia", "https://buena", str(tmp_path)])
    assert exc.value.code == 1
    assert nombres(falso) == ["titulo de buena"]
    assert "playlist está vacía" in capsys.readouterr().err


def test_todo_bien_no_hace_exit(falso, tmp_path):
    assert cli.main(["-y", "https://a", str(tmp_path)]) is None


def test_con_y_no_pregunta_el_nombre(falso, monkeypatch, tmp_path):
    def input_prohibido(*a):
        raise AssertionError("no debería preguntar")

    monkeypatch.setattr("builtins.input", input_prohibido)
    cli.main(["-y", "https://a", str(tmp_path)])
    assert nombres(falso) == ["titulo de a"]


def test_sin_y_pregunta_el_nombre(falso, monkeypatch, tmp_path):
    preguntas = []

    def fake_input(prompt=""):
        preguntas.append(prompt)
        return "  mi nombre  "

    monkeypatch.setattr("builtins.input", fake_input)
    cli.main(["https://a", str(tmp_path)])
    assert len(preguntas) == 1
    assert nombres(falso) == ["mi nombre"]


def test_enter_vacio_usa_el_titulo(falso, monkeypatch, tmp_path):
    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    cli.main(["https://a", str(tmp_path)])
    assert nombres(falso) == ["titulo de a"]


def test_el_nombre_pasa_por_limpiar_nombre(falso, tmp_path):
    falso["entradas"]["https://a"] = [Entrada("https://a", "AC/DC: Back in Black")]
    cli.main(["-y", "https://a", str(tmp_path)])
    assert nombres(falso) == ["AC_DC_ Back in Black"]


def test_el_nombre_escrito_a_mano_tambien_se_limpia(falso, monkeypatch, tmp_path):
    monkeypatch.setattr("builtins.input", lambda prompt="": "a/b")
    cli.main(["https://a", str(tmp_path)])
    assert nombres(falso) == ["a_b"]


def test_opciones_llegan_a_procesar(falso, tmp_path):
    cli.main(
        [
            "-y",
            "--camelot",
            "--sin-tonalidad",
            "--bpm-range",
            "90-180",
            "--start",
            "1:00",
            "--end",
            "2:00",
            "https://a",
            str(tmp_path),
        ]
    )
    ((_, op),) = falso["procesar"]
    assert op.camelot is True
    assert op.tonalidad is False
    assert op.bpm_rango == (90.0, 180.0)
    assert (op.inicio, op.fin) == (60.0, 120.0)


def test_destino_que_parece_url_es_error_de_argparse(falso, capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["https://a", "https://b"])
    assert exc.value.code == 2
    assert "carpeta de destino" in capsys.readouterr().err
    assert falso["expandir"] == []


@pytest.mark.parametrize("start, end", [("2:00", "1:00"), ("1:00", "1:00")])
def test_end_antes_de_start_es_error_de_argparse(falso, tmp_path, capsys, start, end):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--start", start, "--end", end, "https://a", str(tmp_path)])
    assert exc.value.code == 2
    assert "--end" in capsys.readouterr().err


def test_start_invalido_es_error_de_argparse(falso, tmp_path):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--start", "abc", "https://a", str(tmp_path)])
    assert exc.value.code == 2


def test_ctrl_c_en_el_input_sale_limpio(falso, monkeypatch, tmp_path):
    def interrumpe(prompt=""):
        raise KeyboardInterrupt

    monkeypatch.setattr("builtins.input", interrumpe)
    with pytest.raises(SystemExit) as exc:
        cli.main(["https://a", "https://b", str(tmp_path)])
    assert "cancelado" in exc.value.code
    assert falso["procesar"] == []


def test_eof_en_el_input_sale_limpio(falso, monkeypatch, tmp_path):
    def eof(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", eof)
    with pytest.raises(SystemExit) as exc:
        cli.main(["https://a", str(tmp_path)])
    assert "cancelado" in exc.value.code


def test_error_de_descarga_sin_traceback(falso, tmp_path, capsys):
    falso["fallan"].add("titulo")
    with pytest.raises(SystemExit) as exc:
        cli.main(["-y", "https://a", str(tmp_path)])
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "error: HTTP Error 429" in err
    assert "Traceback" not in err
    assert "caused by" not in err


def test_fallo_interno_de_yt_dlp_sin_traceback(monkeypatch, tmp_path, capsys):
    class YDLRoto:
        def __init__(self, opts):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, url, download):
            raise KeyError("play-av")

    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", YDLRoto)
    with pytest.raises(SystemExit) as exc:
        cli.main(["-y", "https://a", str(tmp_path)])
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "uv lock --upgrade-package yt-dlp" in err
    assert "Traceback" not in err


def test_rango_bpm_valido():
    assert cli.rango_bpm("90-180") == (90.0, 180.0)
    assert cli.rango_bpm("85.5-171") == (85.5, 171.0)


@pytest.mark.parametrize("texto", ["90", "180-90", "0-100", "a-b", "90-120-180", "-90-180"])
def test_rango_bpm_invalido(texto):
    with pytest.raises(argparse.ArgumentTypeError):
        cli.rango_bpm(texto)
