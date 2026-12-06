**English** | [Español](README.es.md)

# cratedig 🎛️

[![CI](https://github.com/dextbrawl/cratedig/actions/workflows/ci.yml/badge.svg)](https://github.com/dextbrawl/cratedig/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
![Analysis](https://img.shields.io/badge/analysis-pure%20DSP%2C%20no%20AI-ff69b4)
[![License](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)

A command-line tool for music producers. It grabs audio from a URL or playlist (or reads your own sample folders), detects the BPM and the key, and renames each file like `funkloop_120BPM_Am.wav`, ready to drag into Ableton or any DAW.

<p align="center">
  <img src="demo/demo.gif" alt="cratedig demo: downloads, trims, detects 104 BPM and Am (8A) and saves funkloop_104BPM_8A.wav" width="800">
</p>

<sub>Demo audio: "Funk Game Loop" by Kevin MacLeod ([incompetech.com](https://incompetech.com)), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The demo is regenerated with `vhs demo/demo.tape`.</sub>

## Installation

You never opened a terminal before? No problem, it only takes three steps.

**1. Open a terminal**

- **macOS**: press `Cmd + Space`, type `Terminal` and hit Enter.
- **Windows**: press the Windows key, type `PowerShell` and hit Enter.
- **Linux**: you know the drill.

**2. Paste ONE line and hit Enter**

macOS / Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh && ~/.local/bin/uv tool install git+https://github.com/dextbrawl/cratedig
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"; uv tool install git+https://github.com/dextbrawl/cratedig
```

> If PowerShell says `uv` is not found, close it, open it again and run only the second part: `uv tool install git+https://github.com/dextbrawl/cratedig`.

What it does: installs [uv](https://docs.astral.sh/uv/) (Astral's Python manager) and then cratedig. You do **not** need to install Python or ffmpeg yourself, they come bundled.

**3. Check it works.** Close the terminal, open it again and run:

```bash
cratedig --version
```

**Update** (worth doing if downloads stop working, websites change often). If a download fails and a newer version of the downloader is out, cratedig offers to update itself; you can also do it by hand:

```bash
uv tool upgrade cratedig
```

**Uninstall:**

```bash
uv tool uninstall cratedig
```

## Quick start

The pattern is `cratedig SOURCE... DESTINATION`. A source is a URL, a playlist, or a local file or folder.

```bash
# 1. One URL (it asks you for the file name; Enter keeps the original title)
cratedig https://... ~/Music/Samples

# 2. Several URLs or a whole playlist, without asking for names
cratedig https://... https://... ~/Music/Samples -y

# 3. Sort your existing sample folder into a new one
cratedig ~/Music/Samples ~/Music/Samples-sorted

# 4. Keep only 1:23 to 1:45 and use Camelot notation
cratedig https://... ~/Music/Samples --start 1:23 --end 1:45 --camelot
```

> Tip: you do not have to type paths. Drag a folder from Finder into the Terminal window and its path gets pasted.

Resulting names:

| Case | Name |
|---|---|
| Loop | `funkloop_120BPM_Am.wav` |
| Loop with `--camelot` | `funkloop_120BPM_8A.wav` |
| One-shot | `kick_F.wav` |

If a file with that name already exists, you get `_2`, `_3`... instead of an overwrite. If one item fails, the rest keep going and you get a summary at the end.

### Local mode (files and folders)

- It **copies**. Your originals are never touched or moved, so your Ableton projects keep working.
- Subfolders are kept, and so is each file's original format (`.wav`, `.aif`/`.aiff`, `.flac`, `.mp3`, `.ogg`).
- One-shots (shorter than 2 s, or without a clear pulse) get no BPM: `kick_F.wav`.
- Files already tagged (`_120BPM`) are copied as they are.
- Run it again and whatever was already done is skipped.
- Only the first 60 s of each file are analyzed.

## All options

Flag names are in Spanish and console messages are too. Here is what they do:

| Option | What it does |
|---|---|
| `-y`, `--sin-preguntar` | Do not ask for file names; use the original title (URLs only) |
| `--camelot` | Show the key in Camelot notation (`8A`) instead of classic (`Am`), handy for harmonic mixing |
| `--sin-tonalidad` | BPM only, no key (`funkloop_120BPM.wav`). Faster |
| `--bpm-range MIN-MAX` | Double or halve the BPM until it falls inside the range, e.g. `90-180` (fixes the classic 80 vs 160) |
| `--start TIME` | Trim from here (URLs only). Accepts `83`, `1:23` or `1:02:03`. BPM and key are computed on the trimmed part |
| `--end TIME` | Trim up to here. Same formats as `--start` |
| `--version` | Print the version |

## How it works

Everything is classic signal processing. **No AI, no trained models**: just math you can read in the source.

- **BPM**: onset detection and beat tracking with `librosa`.
- **Key**: the harmonic part is separated (HPSS, so drums do not pollute it), a chroma CQT is computed (the energy of each of the 12 notes), and it is correlated with the 24 Krumhansl-Schmuckler key profiles. The best match wins. Output is in classic notation (`Am`) or Camelot (`8A`).
- **Trimming**: the audio is downloaded whole and the WAV is cut sample-exact before analysis.

## Known limitations

- BPM is sometimes detected at half or double speed (80 vs 160). If you know the genre's range, use `--bpm-range` (e.g. `70-140` for hip hop, `120-180` for house/techno/DnB). Without the flag the BPM is not touched.
- The key can be confused with its relative (C vs Am) or with the fifth. On short or very percussive samples, treat it as a hint.
- One-shots have no tempo, so they get no BPM.

## For development

```bash
git clone https://github.com/dextbrawl/cratedig
cd cratedig
uv sync
uv run pytest
```

## Legal notice

This tool is for **personal use** with content you have the right to use (your own material, Creative Commons licenses, public domain, etc.). Downloading content from some platforms may violate their Terms of Service, and sampling copyrighted material without a license is an infringement. You are responsible for how you use it.

## License

Copyright © 2026 dextbrawl.

cratedig is free software under the [GNU GPL v3.0 or later](LICENSE): you can use, study, modify and redistribute it, but any version you distribute (modified or not) must remain GPL, with its source code and this copyright notice.

What you **make with** cratedig (the WAVs, your samples, your music) is yours: the license covers the tool's code, not what comes out of it.
