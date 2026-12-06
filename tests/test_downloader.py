import os
from typing import ClassVar

import pytest

from cratedig import downloader
from cratedig.downloader import Entrada, expandir, wav_temporal


class YDLFalso:
    """YoutubeDL de mentira: guarda las opciones y devuelve `info` en extract_info."""

    info: ClassVar[dict] = {}
    creados: ClassVar[list] = []

    def __init__(self, opts):
        self.opts = opts
        YDLFalso.creados.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def extract_info(self, url, download):
        assert download is False
        return YDLFalso.info


@pytest.fixture
def ydl(monkeypatch):
    YDLFalso.creados = []
    YDLFalso.info = {}
    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", YDLFalso)
    return YDLFalso


def test_video_suelto(ydl):
    ydl.info = {"title": "Mi cancion", "id": "x"}
    assert expandir("https://ejemplo/v") == [Entrada("https://ejemplo/v", "Mi cancion")]


def test_playlist_una_entrada_por_pista(ydl):
    ydl.info = {
        "_type": "playlist",
        "entries": [
            {"url": "https://ejemplo/1", "title": "uno"},
            {"webpage_url": "https://ejemplo/2", "title": "dos"},
        ],
    }
    assert expandir("https://ejemplo/lista") == [
        Entrada("https://ejemplo/1", "uno"),
        Entrada("https://ejemplo/2", "dos"),
    ]


def test_playlist_salta_nones_y_sin_url(ydl):
    ydl.info = {
        "_type": "playlist",
        "entries": [None, {"title": "sin url"}, {"url": "https://ejemplo/ok", "title": "ok"}],
    }
    assert expandir("https://ejemplo/lista") == [Entrada("https://ejemplo/ok", "ok")]


def test_titulo_que_falta_es_audio(ydl):
    ydl.info = {}
    assert expandir("https://ejemplo/v")[0].titulo == "audio"
    ydl.info = {"_type": "playlist", "entries": [{"url": "https://ejemplo/1"}]}
    assert expandir("https://ejemplo/l")[0].titulo == "audio"
    ydl.info = {"title": None}
    assert expandir("https://ejemplo/v")[0].titulo == "audio"


def test_pasa_noplaylist_y_extract_flat(ydl):
    ydl.info = {"title": "x"}
    expandir("https://ejemplo/v")
    opts = ydl.creados[0].opts
    assert opts["noplaylist"] is True
    assert opts["extract_flat"] == "in_playlist"


# --- wav_temporal ---


class YDLDescarga:
    """download() escribe audio.wav en la carpeta del outtmpl."""

    ultima_carpeta = None
    falla = False

    def __init__(self, opts):
        self.opts = opts

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def download(self, urls):
        carpeta = os.path.dirname(self.opts["outtmpl"])
        YDLDescarga.ultima_carpeta = carpeta
        with open(os.path.join(carpeta, "audio.wav"), "wb") as f:
            f.write(b"RIFF")


@pytest.fixture
def descarga(monkeypatch):
    YDLDescarga.ultima_carpeta = None
    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", YDLDescarga)
    return YDLDescarga


def test_devuelve_ruta_que_existe(descarga, tmp_path):
    with wav_temporal("https://ejemplo/v", str(tmp_path)) as ruta:
        assert os.path.isfile(ruta)
        assert ruta.endswith("audio.wav")
        assert os.path.dirname(ruta).startswith(str(tmp_path))


def test_crea_el_destino_si_no_existe(descarga, tmp_path):
    destino = tmp_path / "nueva" / "carpeta"
    with wav_temporal("https://ejemplo/v", str(destino)) as ruta:
        assert os.path.isfile(ruta)


def test_la_carpeta_temporal_desaparece_al_salir(descarga, tmp_path):
    with wav_temporal("https://ejemplo/v", str(tmp_path)):
        assert os.path.isdir(descarga.ultima_carpeta)
    assert not os.path.exists(descarga.ultima_carpeta)
    assert list(tmp_path.iterdir()) == []


def test_la_carpeta_temporal_desaparece_con_excepcion(descarga, tmp_path):
    with pytest.raises(RuntimeError), wav_temporal("https://ejemplo/v", str(tmp_path)):
        raise RuntimeError("boom")
    assert not os.path.exists(descarga.ultima_carpeta)
    assert list(tmp_path.iterdir()) == []


def test_wav_previo_en_destino_no_se_toca(descarga, tmp_path):
    previo = tmp_path / "otro.wav"
    previo.write_bytes(b"mio")
    with wav_temporal("https://ejemplo/v", str(tmp_path)) as ruta:
        assert os.path.dirname(ruta) != str(tmp_path)
    assert previo.read_bytes() == b"mio"


def test_audio_wav_previo_en_destino_no_se_toca(descarga, tmp_path):
    previo = tmp_path / "audio.wav"
    previo.write_bytes(b"mio")
    with wav_temporal("https://ejemplo/v", str(tmp_path)) as ruta:
        assert ruta != str(previo)
    assert previo.read_bytes() == b"mio"


# --- ffmpeg del sistema o el de imageio-ffmpeg ---


def test_con_ffmpeg_en_path_no_pasa_ffmpeg_location(descarga, tmp_path, monkeypatch):
    monkeypatch.setattr(downloader.shutil, "which", lambda nombre: "/usr/bin/ffmpeg")
    monkeypatch.setattr(downloader.imageio_ffmpeg, "get_ffmpeg_exe", lambda: pytest.fail("no toca"))
    opts = {}

    class YDL(YDLDescarga):
        def __init__(self, o):
            super().__init__(o)
            opts.update(o)

    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", YDL)
    with wav_temporal("https://ejemplo/v", str(tmp_path)):
        pass
    assert "ffmpeg_location" not in opts


def test_sin_ffmpeg_en_path_usa_el_de_imageio(descarga, tmp_path, monkeypatch):
    monkeypatch.setattr(downloader.shutil, "which", lambda nombre: None)
    monkeypatch.setattr(downloader.imageio_ffmpeg, "get_ffmpeg_exe", lambda: "/fake/ffmpeg-bin")
    opts = {}

    class YDL(YDLDescarga):
        def __init__(self, o):
            super().__init__(o)
            opts.update(o)

    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", YDL)
    with wav_temporal("https://ejemplo/v", str(tmp_path)):
        pass
    assert opts["ffmpeg_location"] == "/fake/ffmpeg-bin"
