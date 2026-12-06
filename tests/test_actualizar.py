import io
import json
import subprocess
import sys

import pytest
from yt_dlp.utils import DownloadError

from cratedig import actualizar, cli

# la de verdad, antes de que el fixture autouse de conftest la sustituya
VERSION_NUEVA_REAL = actualizar.version_nueva


@pytest.fixture
def pypi(monkeypatch):
    """Simula la respuesta de PyPI; `estado["version"] = None` simula que no hay red."""
    estado = {"version": "2099.1.1"}

    def urlopen(url, timeout):
        assert url == actualizar.URL_PYPI
        if estado["version"] is None:
            raise OSError("sin red")
        return io.BytesIO(json.dumps({"info": {"version": estado["version"]}}).encode())

    monkeypatch.setattr(actualizar.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(actualizar, "version_nueva", VERSION_NUEVA_REAL)
    monkeypatch.setattr(actualizar, "VERSION_YT_DLP", "2026.12.06")
    return estado


@pytest.mark.parametrize(
    ("pypi_version", "esperado"),
    [("2026.12.10", "2026.12.10"), ("2026.12.06", None), ("2026.11.30", None), (None, None)],
)
def test_version_nueva(pypi, pypi_version, esperado):
    pypi["version"] = pypi_version
    assert actualizar.version_nueva() == esperado


def test_version_compara_por_numeros_no_por_texto():
    assert actualizar._version("2026.12.10") > actualizar._version("2026.12.9")
    assert actualizar._version("2026.12.06.1") > actualizar._version("2026.12.06")


@pytest.fixture
def entorno(monkeypatch):
    """Hay versión nueva, terminal interactiva e instalado con uv tool; se registra lo que corre."""
    estado = {"respuesta": "", "uv_tool": True, "codigo": 0, "ejecutado": [], "preguntas": []}
    monkeypatch.setattr(actualizar, "version_nueva", lambda timeout=3.0: "2099.1.1")
    monkeypatch.setattr(actualizar, "instalado_con_uv_tool", lambda: estado["uv_tool"])
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)

    def preguntar(texto):
        estado["preguntas"].append(texto)
        return estado["respuesta"]

    def run(cmd, **kw):
        estado["ejecutado"].append(cmd)
        return subprocess.CompletedProcess(cmd, estado["codigo"])

    monkeypatch.setattr("builtins.input", preguntar)
    monkeypatch.setattr(actualizar.subprocess, "run", run)
    return estado


@pytest.mark.parametrize("respuesta", ["", "s", "Sí", "y"])
def test_si_actualiza(entorno, respuesta):
    entorno["respuesta"] = respuesta
    assert actualizar.ofrecer(preguntar=True) is True
    assert entorno["ejecutado"] == [["uv", "tool", "upgrade", "cratedig"]]
    assert "¿Actualizo ahora? [S/n]" in entorno["preguntas"][0]


def test_no_actualiza(entorno):
    entorno["respuesta"] = "n"
    assert actualizar.ofrecer(preguntar=True) is False
    assert entorno["ejecutado"] == []


def test_actualizacion_que_falla(entorno, capsys):
    entorno["codigo"] = 1
    assert actualizar.ofrecer(preguntar=True) is False
    assert "Prueba a mano: uv tool upgrade cratedig" in capsys.readouterr().err


@pytest.mark.parametrize("caso", ["con_y", "sin_uv_tool", "sin_terminal"])
def test_solo_muestra_el_comando(entorno, monkeypatch, capsys, caso):
    if caso == "sin_uv_tool":
        entorno["uv_tool"] = False
    if caso == "sin_terminal":
        monkeypatch.setattr(sys.stdin, "isatty", lambda: False, raising=False)
    assert actualizar.ofrecer(preguntar=caso != "con_y") is False
    assert entorno["preguntas"] == [] and entorno["ejecutado"] == []
    assert "uv tool upgrade cratedig" in capsys.readouterr().err


def test_sin_version_nueva_no_dice_nada(entorno, monkeypatch, capsys):
    monkeypatch.setattr(actualizar, "version_nueva", lambda timeout=3.0: None)
    assert actualizar.ofrecer(preguntar=True) is False
    assert capsys.readouterr() == ("", "") and entorno["preguntas"] == []


def test_instalado_con_uv_tool(monkeypatch, tmp_path):
    tools = tmp_path / "tools"
    (tools / "cratedig").mkdir(parents=True)
    monkeypatch.setattr(actualizar.shutil, "which", lambda _: "/usr/bin/uv")
    monkeypatch.setattr(
        actualizar.subprocess,
        "run",
        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, stdout=f"{tools}\n"),
    )
    monkeypatch.setattr(sys, "prefix", str(tools / "cratedig"))
    assert actualizar.instalado_con_uv_tool() is True
    monkeypatch.setattr(sys, "prefix", str(tmp_path / "proyecto" / ".venv"))
    assert actualizar.instalado_con_uv_tool() is False
    monkeypatch.setattr(actualizar.shutil, "which", lambda _: None)
    assert actualizar.instalado_con_uv_tool() is False


def _cli_con_fallos(monkeypatch, tmp_path, ofrecer):
    def bajar(*a):
        raise DownloadError("ERROR: HTTP Error 403")

    monkeypatch.setattr(cli, "expandir", lambda url: [cli.Entrada(url, url)])
    monkeypatch.setattr(cli, "_bajar", bajar)
    monkeypatch.setattr(actualizar, "ofrecer", ofrecer)
    return ["https://a", "https://b", str(tmp_path), "-y"]


def test_cli_ofrece_una_sola_vez(monkeypatch, tmp_path):
    llamadas = []
    args = _cli_con_fallos(monkeypatch, tmp_path, lambda preguntar: llamadas.append(preguntar))
    with pytest.raises(SystemExit) as e:
        cli.main(args)
    assert e.value.code == 1
    assert llamadas == [False]  # con -y no se pregunta


def test_cli_tras_actualizar_pide_relanzar(monkeypatch, tmp_path):
    args = _cli_con_fallos(monkeypatch, tmp_path, lambda preguntar: True)
    with pytest.raises(SystemExit) as e:
        cli.main(args)
    assert "Vuelve a lanzar" in str(e.value.code)
