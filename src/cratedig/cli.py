# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 dextbrawl

import argparse
import os
import sys

from yt_dlp.utils import DownloadError

from cratedig import __version__, actualizar
from cratedig.downloader import Entrada, expandir, wav_temporal
from cratedig.local import Archivo, buscar_audios, procesar_local
from cratedig.naming import limpiar_nombre
from cratedig.proceso import Opciones, procesar
from cratedig.recorte import ErrorRecorte, parse_tiempo


def crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cratedig",
        description=(
            "Descarga audio de URLs (o playlists) o toma archivos y carpetas locales, "
            "y lo guarda con su BPM y tonalidad en el nombre. Los locales se copian "
            "(el original no se toca) y conservan su formato."
        ),
    )
    parser.add_argument(
        "fuentes",
        nargs="+",
        metavar="FUENTE",
        help="URL (audio/vídeo o playlist), archivo de audio o carpeta (se recorre entera)",
    )
    parser.add_argument("destino", help="carpeta donde guardar los resultados")
    parser.add_argument(
        "-y",
        "--sin-preguntar",
        action="store_true",
        help="no preguntar el nombre: usa el título original (solo URLs)",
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
        parser.error("falta la carpeta de destino (va al final, después de las fuentes)")
    locales = [f for f in args.fuentes if "://" not in f]
    for ruta in locales:
        if not os.path.exists(ruta):
            parser.error(f"no existe: {ruta}")
        if os.path.isdir(ruta) and os.path.realpath(ruta) == os.path.realpath(args.destino):
            parser.error(f"el destino no puede ser la misma carpeta que la fuente: {ruta}")
    if locales and (args.start is not None or args.end is not None):
        parser.error("--start/--end solo funcionan con URLs")
    if args.start is not None and args.end is not None and args.end <= args.start:
        parser.error("--end tiene que ir después de --start")

    opciones = Opciones(
        tonalidad=not args.sin_tonalidad,
        camelot=args.camelot,
        bpm_rango=args.bpm_range,
        inicio=args.start,
        fin=args.end,
    )

    guardados = 0
    saltados = 0
    fallos: list[tuple[str, str]] = []
    ofrecido = False

    def error_descarga(titulo: str, e: DownloadError) -> None:
        # la primera vez que falla yt-dlp se mira si hay versión nueva (las webs cambian)
        nonlocal ofrecido
        _fallo(fallos, titulo, _mensaje_limpio(e))
        if ofrecido:
            return
        ofrecido = True
        if actualizar.ofrecer(preguntar=not args.sin_preguntar):
            sys.exit("✅ Actualizado. Vuelve a lanzar el mismo comando.")

    try:
        # primero se expande todo (playlists → pistas, carpetas → archivos) para numerar
        entradas: list[Entrada | Archivo] = []
        for fuente in args.fuentes:
            if "://" not in fuente:
                audios = buscar_audios(fuente, args.destino)
                if not audios:
                    _fallo(fallos, fuente, "no hay archivos de audio")
                entradas.extend(audios)
                continue
            try:
                nuevas = expandir(fuente)
            except DownloadError as e:
                error_descarga(fuente, e)
                continue
            if not nuevas:
                _fallo(fallos, fuente, "la playlist está vacía o no tiene pistas disponibles")
                continue
            if len(nuevas) > 1:
                print(f"📀 Playlist con {len(nuevas)} pistas")
            entradas.extend(nuevas)

        for i, entrada in enumerate(entradas, 1):
            if len(entradas) > 1:
                print(f"\n[{i}/{len(entradas)}] {entrada.titulo}")
            try:
                if isinstance(entrada, Archivo):
                    estado, _ = procesar_local(entrada, args.destino, opciones)
                    if estado == "ya_estaba":
                        saltados += 1
                    else:
                        guardados += 1
                else:
                    _bajar(entrada, args.destino, opciones, args.sin_preguntar)
                    guardados += 1
            except DownloadError as e:
                error_descarga(entrada.titulo, e)
            except ErrorRecorte as e:
                _fallo(fallos, entrada.titulo, str(e))
            except Exception as e:
                if not isinstance(entrada, Archivo):
                    raise
                _fallo(fallos, entrada.titulo, f"no se pudo procesar ({e})")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\ncancelado")

    if guardados + saltados + len(fallos) > 1:
        print(f"\n✅ {guardados} guardados, ⏭️ {saltados} ya estaban, ❌ {len(fallos)} con error")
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
