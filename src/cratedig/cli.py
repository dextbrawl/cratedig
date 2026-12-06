# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

import argparse
import sys

from yt_dlp.utils import DownloadError

from cratedig import __version__
from cratedig.downloader import Entrada, expandir, wav_temporal
from cratedig.naming import limpiar_nombre
from cratedig.proceso import Opciones, procesar
from cratedig.recorte import ErrorRecorte, parse_tiempo


def crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cratedig",
        description=(
            "Descarga audio de una o varias URLs (o playlists), lo pasa a WAV "
            "y lo renombra con su BPM y tonalidad."
        ),
    )
    parser.add_argument("urls", nargs="+", metavar="URL", help="URL del audio/vídeo o playlist")
    parser.add_argument("destino", help="carpeta donde guardar los WAV")
    parser.add_argument(
        "-y",
        "--sin-preguntar",
        action="store_true",
        help="no preguntar el nombre: usa el título original",
    )
    parser.add_argument(
        "--camelot",
        action="store_true",
        help="tonalidad en notación Camelot (8A) en vez de clásica (Am)",
    )
    parser.add_argument(
        "--sin-tonalidad",
        action="store_true",
        help="no detectar tonalidad (más rápido), solo BPM",
    )
    parser.add_argument(
        "--bpm-range",
        type=rango_bpm,
        metavar="MIN-MAX",
        help="dobla o divide a la mitad el BPM hasta que caiga en este rango (p. ej. 90-180)",
    )
    parser.add_argument(
        "--start",
        type=tiempo,
        metavar="TIEMPO",
        help="recorta desde aquí (83, 1:23 o 1:02:03)",
    )
    parser.add_argument(
        "--end",
        type=tiempo,
        metavar="TIEMPO",
        help="recorta hasta aquí (83, 1:23 o 1:02:03)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = crear_parser()
    args = parser.parse_args(argv)
    if "://" in args.destino:
        # `cratedig URL1 URL2` sin carpeta: la última URL acabaría como nombre de carpeta
        parser.error("falta la carpeta de destino (va al final, después de las URLs)")
    if args.start is not None and args.end is not None and args.end <= args.start:
        parser.error("--end tiene que ir después de --start")

    opciones = Opciones(
        tonalidad=not args.sin_tonalidad,
        camelot=args.camelot,
        bpm_rango=args.bpm_range,
        inicio=args.start,
        fin=args.end,
    )

    guardados: list[str] = []
    fallos: list[tuple[str, str]] = []
    try:
        # primero se expanden todas (playlists → pistas) para numerar sobre el total
        entradas: list[Entrada] = []
        for url in args.urls:
            try:
                nuevas = expandir(url)
            except DownloadError as e:
                _fallo(fallos, url, _mensaje_limpio(e))
                continue
            if not nuevas:
                _fallo(fallos, url, "la playlist está vacía o no tiene pistas disponibles")
                continue
            if len(nuevas) > 1:
                print(f"📀 Playlist con {len(nuevas)} pistas")
            entradas.extend(nuevas)

        for i, entrada in enumerate(entradas, 1):
            if len(entradas) > 1:
                print(f"\n[{i}/{len(entradas)}] {entrada.titulo}")
            try:
                guardados.append(_bajar(entrada, args.destino, opciones, args.sin_preguntar))
            except DownloadError as e:
                _fallo(fallos, entrada.titulo, _mensaje_limpio(e))
            except ErrorRecorte as e:
                _fallo(fallos, entrada.titulo, str(e))
    except (KeyboardInterrupt, EOFError):
        sys.exit("\ncancelado")

    if len(guardados) + len(fallos) > 1:
        print(f"\n✅ {len(guardados)} guardados, ❌ {len(fallos)} con error")
        for titulo, msg in fallos:
            print(f"   - {titulo}: {msg}", file=sys.stderr)
    if fallos:
        sys.exit(1)


def _bajar(entrada: Entrada, destino: str, opciones: Opciones, sin_preguntar: bool) -> str:
    nombre = entrada.titulo
    if not sin_preguntar:
        nombre = input(f"Nombre del archivo [{entrada.titulo}]: ").strip() or entrada.titulo
    nombre = limpiar_nombre(nombre)
    with wav_temporal(entrada.url, destino) as ruta_wav:
        return procesar(ruta_wav, destino, nombre, opciones)


def _fallo(fallos: list[tuple[str, str]], titulo: str, msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    fallos.append((titulo, msg))


def tiempo(texto: str) -> float:
    """parse_tiempo para argparse (mensaje de error propio en vez del genérico)."""
    try:
        return parse_tiempo(texto)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from None


def rango_bpm(texto: str) -> tuple[float, float]:
    """`"90-180"` → `(90.0, 180.0)`, para argparse."""
    try:
        minimo, maximo = (float(x) for x in texto.split("-"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{texto}' no es un rango tipo 90-180") from None
    if not 0 < minimo < maximo:
        raise argparse.ArgumentTypeError(
            f"'{texto}': el mínimo tiene que ser >0 y menor que el máximo"
        )
    return minimo, maximo


def _mensaje_limpio(e: DownloadError) -> str:
    """Quita el prefijo `ERROR:` de yt-dlp y la coletilla `(caused by ...)`."""
    msg = str(e).removeprefix("ERROR: ")
    return msg.split(" (caused by ")[0]


if __name__ == "__main__":
    main()
