# cratedig 🎛️

[![CI](https://github.com/dextbrawl/cratedig/actions/workflows/ci.yml/badge.svg)](https://github.com/dextbrawl/cratedig/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
![Análisis](https://img.shields.io/badge/an%C3%A1lisis-DSP%20puro%2C%20sin%20IA-ff69b4)
[![Licencia](https://img.shields.io/badge/licencia-GPL--3.0-blue)](LICENSE)

CLI para productores: baja el audio de una o varias URLs (o una playlist entera), lo convierte a WAV, detecta el BPM y la tonalidad y lo renombra como `<nombre>_<BPM>BPM_<tono>.wav` para arrastrarlo directo a Ableton (o tu DAW).

<p align="center">
  <img src="demo/demo.gif" alt="Demo de cratedig: descarga, recorta, detecta 104 BPM y Am (8A) y guarda funkloop_104BPM_8A.wav" width="800">
</p>

<sub>Audio de la demo: "Funk Game Loop" de Kevin MacLeod ([incompetech.com](https://incompetech.com)), licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). La demo se regenera con `vhs demo/demo.tape`.</sub>

## Requisitos

- Python ≥ 3.11
- [uv](https://docs.astral.sh/uv/)
- [ffmpeg](https://ffmpeg.org/) en el PATH (`brew install ffmpeg` en macOS)

## Instalación

Como herramienta global:

```bash
uv tool install git+https://github.com/dextbrawl/cratedig
```

Para desarrollo:

```bash
git clone https://github.com/dextbrawl/cratedig
cd cratedig
uv sync
uv run cratedig <URL> <carpeta_destino>
```

Sin uv también vale con pip:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

## Uso

```bash
cratedig <URL> [<URL> ...] <carpeta_destino> [opciones]
```

Por cada pista te pregunta el nombre del archivo (Enter = título original) y guarda `<nombre>_<BPM>BPM_<tono>.wav` en la carpeta destino. Si ya existe un archivo con ese nombre, guarda `_2`, `_3`... en vez de pisarlo.

Puedes pasar varias URLs y playlists a la vez; si una falla, las demás siguen y al final sale un resumen.

```bash
cratedig https://... https://... ./samples           # varias URLs
cratedig https://...playlist... ./samples -y         # playlist entera sin preguntar nombres
cratedig https://... ./samples --start 1:23 --end 1:45 --bpm-range 90-180
```

| Opción | Qué hace |
|---|---|
| `-y`, `--sin-preguntar` | No pregunta el nombre: usa el título original |
| `--camelot` | Tonalidad en notación Camelot (`fufunk_120BPM_8A.wav`), útil para mezclar en armonía |
| `--sin-tonalidad` | Solo BPM (`fufunk_120BPM.wav`), más rápido |
| `--start 1:23` / `--end 1:45` | Se queda solo con ese trozo (vale `83`, `1:23`, `1:02:03`). El BPM y la tonalidad se calculan sobre el trozo |
| `--bpm-range 90-180` | Dobla o divide a la mitad el BPM hasta que caiga en el rango (arregla el típico 80 vs 160) |

> ⚠️ La detección de BPM a veces sale a la mitad o al doble (80 vs 160). Si sabes por dónde anda el género, usa `--bpm-range` (p. ej. `70-140` para hip hop, `120-180` para house/techno/DnB).
>
> ⚠️ La tonalidad se estima con perfiles de Krumhansl-Schmuckler: a veces confunde una tonalidad con su relativa (C vs Am) o con la de una quinta. En samples cortos o muy percusivos, tómala como orientación.
>
> 💡 Si un enlace que antes funcionaba empieza a fallar, casi siempre es que la web ha cambiado y toca actualizar yt-dlp: `uv tool upgrade cratedig` (instalación global) o `uv lock --upgrade-package yt-dlp && uv sync` (desarrollo).

## Cómo funciona

Todo es procesado de señal clásico, sin modelos de IA:

- **BPM**: `librosa.beat.beat_track` detecta los ataques (onsets) y busca su periodicidad.
- **Tonalidad**: se separa la parte armónica (HPSS, para que la batería no ensucie), se calcula el cromagrama (energía de cada una de las 12 notas, con la transformada Q constante) y se correlaciona con los 24 perfiles de tonalidad de Krumhansl-Kessler; gana el que más se parece.
- **Recorte**: se descarga entero y se corta el WAV exacto a la muestra antes de analizar.

## Desarrollo

```bash
uv sync                 # instala deps + grupo dev
uv run pytest           # tests
uv run ruff check .     # lint
uv run ruff format .    # formato
uv export --no-dev --no-hashes -o requirements.txt   # regenerar requirements.txt
```

## Estructura

```
cratedig/
├── src/cratedig/
│   ├── cli.py          # argumentos, varias URLs/playlists y resumen
│   ├── downloader.py   # yt-dlp: expandir playlists y descargar a WAV temporal
│   ├── proceso.py      # recorte → análisis → nombre final
│   ├── analysis.py     # detección de BPM y tonalidad con librosa
│   ├── recorte.py      # recorte del WAV (--start / --end)
│   └── naming.py       # limpieza de nombres de archivo
├── tests/
├── demo/               # demo.tape (vhs) → demo.gif del README
├── .github/workflows/  # CI: ruff + pytest
├── pyproject.toml
├── uv.lock
└── requirements.txt
```

## Roadmap

- [x] Detección de tonalidad (`fufunk_120BPM_Am.wav`, opción Camelot `8A`)
- [x] Corrección mitad/doble de BPM (`--bpm-range 90-180`)
- [x] Recorte (`--start 1:23 --end 1:45`)
- [x] Varias URLs / playlists, flag para no preguntar nombre
- [x] CI (ruff + pytest)
- [x] GIF de demo en el README
- [ ] Separación de stems con técnicas clásicas (HPSS, REPET), sin IA

## Aviso legal

Esta herramienta es para **uso personal** y con contenido que tengas derecho a usar (material propio, licencias Creative Commons, dominio público, etc.). Descargar contenido de plataformas como YouTube puede violar sus Términos de Servicio, y samplear material con copyright sin licencia es una infracción. Tú eres responsable de cómo la usas.

## Licencia

Copyright © 2026 dextbrawl.

cratedig es software libre bajo la [GNU GPL v3.0 o posterior](LICENSE): puedes usarlo, estudiarlo, modificarlo y redistribuirlo, pero cualquier versión que distribuyas (modificada o no) tiene que seguir siendo GPL, con su código fuente y este aviso de copyright.

Lo que **crees con** cratedig (los WAV, tus samples, tu música) es tuyo: la licencia cubre el código de la herramienta, no lo que sale de ella.
