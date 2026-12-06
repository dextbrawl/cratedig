[English](README.md) | **Español**

# cratedig 🎛️

[![CI](https://github.com/dextbrawl/cratedig/actions/workflows/ci.yml/badge.svg)](https://github.com/dextbrawl/cratedig/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
![Análisis](https://img.shields.io/badge/an%C3%A1lisis-DSP%20puro%2C%20sin%20IA-ff69b4)
[![Licencia](https://img.shields.io/badge/licencia-GPL--3.0-blue)](LICENSE)

Herramienta de terminal para productores. Baja audio de una URL o playlist (o lee tus carpetas de samples), detecta el BPM y la tonalidad y renombra cada archivo como `funkloop_120BPM_Am.wav`, listo para arrastrar a Ableton o a tu DAW.

<p align="center">
  <img src="demo/demo.gif" alt="Demo de cratedig: descarga, recorta, detecta 104 BPM y Am (8A) y guarda funkloop_104BPM_8A.wav" width="800">
</p>

<sub>Audio de la demo: "Funk Game Loop" de Kevin MacLeod ([incompetech.com](https://incompetech.com)), licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). La demo se regenera con `vhs demo/demo.tape`.</sub>

## Instalación

¿Nunca has abierto una terminal? Sin problema, son tres pasos.

**1. Abre una terminal**

- **macOS**: pulsa `Cmd + Espacio`, escribe `Terminal` y Enter.
- **Windows**: pulsa la tecla Windows, escribe `PowerShell` y Enter.
- **Linux**: ya sabes.

**2. Pega UNA línea y pulsa Enter**

macOS / Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh && ~/.local/bin/uv tool install git+https://github.com/dextbrawl/cratedig
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"; uv tool install git+https://github.com/dextbrawl/cratedig
```

> Si PowerShell dice que no encuentra `uv`, ciérralo, ábrelo otra vez y ejecuta solo la segunda parte: `uv tool install git+https://github.com/dextbrawl/cratedig`.

Qué hace: instala [uv](https://docs.astral.sh/uv/) (el gestor de Python de Astral) y después cratedig. **No** hace falta instalar Python ni ffmpeg a mano, van incluidos.

**3. Comprueba que funciona.** Cierra la terminal, ábrela de nuevo y ejecuta:

```bash
cratedig --version
```

**Actualizar** (recomendable si las descargas dejan de funcionar, las webs cambian a menudo). Si una descarga falla y hay una versión nueva del descargador, cratedig te ofrece actualizar él solo; también puedes hacerlo a mano:

```bash
uv tool upgrade cratedig
```

**Desinstalar:**

```bash
uv tool uninstall cratedig
```

## Uso rápido

El patrón es `cratedig FUENTE... DESTINO`. Una fuente es una URL, una playlist, o un archivo o carpeta local.

```bash
# 1. Una URL (te pregunta el nombre del archivo; Enter = título original)
cratedig https://... ~/Music/Samples

# 2. Varias URLs o una playlist entera, sin preguntar nombres
cratedig https://... https://... ~/Music/Samples -y

# 3. Ordenar tu carpeta de samples en otra nueva
cratedig ~/Music/Samples ~/Music/Samples-ordenados

# 4. Quedarte solo con el trozo 1:23 a 1:45 y usar notación Camelot
cratedig https://... ~/Music/Samples --start 1:23 --end 1:45 --camelot
```

> Truco: no hace falta escribir las rutas. Arrastra una carpeta desde el Finder a la ventana de Terminal y se pega su ruta.

Nombres resultantes:

| Caso | Nombre |
|---|---|
| Loop | `funkloop_120BPM_Am.wav` |
| Loop con `--camelot` | `funkloop_120BPM_8A.wav` |
| One-shot | `kick_F.wav` |

Si ya existe un archivo con ese nombre, guarda `_2`, `_3`... en vez de pisarlo. Si uno falla, los demás siguen y al final sale un resumen.

### Modo local (archivos y carpetas)

- **Copia**. Nunca toca ni mueve tus originales, así tus proyectos de Ableton no se rompen.
- Mantiene las subcarpetas y el formato original de cada archivo (`.wav`, `.aif`/`.aiff`, `.flac`, `.mp3`, `.ogg`).
- Los one-shots (menos de 2 s o sin pulso claro) salen sin BPM: `kick_F.wav`.
- Los ya etiquetados (`_120BPM`) se copian tal cual.
- Si lo vuelves a ejecutar, se salta lo que ya estaba hecho.
- Analiza como mucho los primeros 60 s de cada archivo.

## Todas las opciones

| Opción | Qué hace |
|---|---|
| `-y`, `--sin-preguntar` | No pregunta el nombre: usa el título original (solo URLs) |
| `--camelot` | Tonalidad en notación Camelot (`8A`) en vez de clásica (`Am`), útil para mezclar en armonía |
| `--sin-tonalidad` | Solo BPM, sin tonalidad (`funkloop_120BPM.wav`). Más rápido |
| `--bpm-range MIN-MAX` | Dobla o divide a la mitad el BPM hasta que caiga en el rango, p. ej. `90-180` (arregla el típico 80 vs 160) |
| `--start TIEMPO` | Recorta desde aquí (solo URLs). Vale `83`, `1:23` o `1:02:03`. BPM y tonalidad se calculan sobre el trozo |
| `--end TIEMPO` | Recorta hasta aquí. Mismos formatos que `--start` |
| `--version` | Muestra la versión |

## Cómo funciona

Todo es procesado de señal clásico. **Sin IA, sin modelos entrenados**: solo matemáticas que puedes leer en el código.

- **BPM**: detección de onsets y beat tracking con `librosa`.
- **Tonalidad**: se separa la parte armónica (HPSS, para que la batería no ensucie), se calcula el chroma CQT (la energía de cada una de las 12 notas) y se correlaciona con los 24 perfiles de tonalidad de Krumhansl-Schmuckler. Gana el que más se parece. Sale en notación clásica (`Am`) o Camelot (`8A`).
- **Recorte**: se descarga entero y se corta el WAV exacto a la muestra antes de analizar.

## Limitaciones conocidas

- El BPM a veces sale a la mitad o al doble (80 vs 160). Si sabes por dónde anda el género, usa `--bpm-range` (p. ej. `70-140` para hip hop, `120-180` para house/techno/DnB). Sin el flag no se toca el BPM.
- La tonalidad puede confundirse con su relativa (C vs Am) o con la quinta. En samples cortos o muy percusivos, tómala como orientación.
- Los one-shots no tienen tempo, así que salen sin BPM.

## Para desarrollo

```bash
git clone https://github.com/dextbrawl/cratedig
cd cratedig
uv sync
uv run pytest
```

## Aviso legal

Esta herramienta es para **uso personal** y con contenido que tengas derecho a usar (material propio, licencias Creative Commons, dominio público, etc.). Descargar contenido de algunas plataformas puede violar sus Términos de Servicio, y samplear material con copyright sin licencia es una infracción. Tú eres responsable de cómo la usas.

## Licencia

Copyright © 2026 dextbrawl.

cratedig es software libre bajo la [GNU GPL v3.0 o posterior](LICENSE): puedes usarlo, estudiarlo, modificarlo y redistribuirlo, pero cualquier versión que distribuyas (modificada o no) tiene que seguir siendo GPL, con su código fuente y este aviso de copyright.

Lo que **crees con** cratedig (los WAV, tus samples, tu música) es tuyo: la licencia cubre el código de la herramienta, no lo que sale de ella.
