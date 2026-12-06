# cratedig

CLI para productores: baja el audio de una URL, lo convierte a WAV, detecta el BPM y la tonalidad y lo renombra como `<nombre>_<BPM>BPM_<tono>.wav` para arrastrarlo directo a Ableton (o tu DAW).

```
$ cratedig https://... ./samples
Nombre del archivo [titulo del video]: fufunk
🎵 Descargando...
🥁 Analizando BPM y tonalidad...
BPM detectado: 120
Tonalidad detectada: Am (8A)
God. Guardado como: fufunk_120BPM_Am.wav
```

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
cratedig <URL> <carpeta_destino>
```

Te pregunta el nombre del archivo (Enter = título original) y guarda `<nombre>_<BPM>BPM_<tono>.wav` en la carpeta destino.

| Opción | Qué hace |
|---|---|
| `--camelot` | Tonalidad en notación Camelot (`fufunk_120BPM_8A.wav`), útil para mezclar en armonía |
| `--sin-tonalidad` | Solo BPM (`fufunk_120BPM.wav`), más rápido |
| `--start 1:23` / `--end 1:45` | Se queda solo con ese trozo (vale `83`, `1:23`, `1:02:03`). El BPM y la tonalidad se calculan sobre el trozo |
| `--bpm-range 90-180` | Dobla o divide a la mitad el BPM hasta que caiga en el rango (arregla el típico 80 vs 160) |

> ⚠️ La detección de BPM a veces sale a la mitad o al doble (80 vs 160). Si sabes por dónde anda el género, usa `--bpm-range` (p. ej. `70-140` para hip hop, `120-180` para house/techno/DnB).
>
> ⚠️ La tonalidad se estima con perfiles de Krumhansl-Schmuckler: a veces confunde una tonalidad con su relativa (C vs Am) o con la de una quinta. En samples cortos o muy percusivos, tómala como orientación.

## Desarrollo

```bash
uv sync                 # instala deps + grupo dev
uv run pytest           # tests
uv run ruff check .     # lint
uv export --no-dev --no-hashes -o requirements.txt   # regenerar requirements.txt
```

## Estructura

```
cratedig/
├── src/cratedig/
│   ├── cli.py          # argumentos y flujo principal
│   ├── downloader.py   # descarga con yt-dlp + renombrado
│   ├── analysis.py     # detección de BPM y tonalidad con librosa
│   ├── recorte.py      # recorte del WAV (--start / --end)
│   └── naming.py       # limpieza de nombres de archivo
├── tests/
├── pyproject.toml
├── uv.lock
└── requirements.txt
```

## Roadmap

- [x] Detección de tonalidad (`fufunk_120BPM_Am.wav`, opción Camelot `8A`)
- [x] Corrección mitad/doble de BPM (`--bpm-range 90-180`)
- [x] Recorte (`--start 1:23 --end 1:45`)
- [ ] Separación de stems opcional con demucs (`--stems`)
- [ ] Varias URLs / playlists, flag para no preguntar nombre

## Aviso legal

Esta herramienta es para **uso personal** y con contenido que tengas derecho a usar (material propio, licencias Creative Commons, dominio público, etc.). Descargar contenido de plataformas como YouTube puede violar sus Términos de Servicio, y samplear material con copyright sin licencia es una infracción. Tú eres responsable de cómo la usas.

## Licencia

[MIT](LICENSE)
