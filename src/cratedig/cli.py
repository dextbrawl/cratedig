import argparse
import sys

from yt_dlp.utils import DownloadError

from cratedig import __version__
from cratedig.downloader import descargar_wav, obtener_titulo
from cratedig.naming import limpiar_nombre
from cratedig.recorte import ErrorRecorte, parse_tiempo


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="cratedig",
        description="Descarga audio de una URL, lo pasa a WAV y lo renombra con su BPM y tonalidad.",
    )
    parser.add_argument("url", help="URL del audio/vídeo")
    parser.add_argument("destino", help="carpeta donde guardar el WAV")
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
    args = parser.parse_args()
    if args.start is not None and args.end is not None and args.end <= args.start:
        parser.error("--end tiene que ir después de --start")

    try:
        titulo = obtener_titulo(args.url)
        nombre = input(f"Nombre del archivo [{titulo}]: ").strip() or titulo
        nombre = limpiar_nombre(nombre)

        descargar_wav(
            args.url,
            args.destino,
            nombre,
            tonalidad=not args.sin_tonalidad,
            camelot=args.camelot,
            bpm_rango=args.bpm_range,
            inicio=args.start,
            fin=args.end,
        )
    except DownloadError as e:
        sys.exit(f"error: {_mensaje_limpio(e)}")
    except ErrorRecorte as e:
        sys.exit(f"error: {e}")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\ncancelado")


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
        raise argparse.ArgumentTypeError(f"'{texto}': el mínimo tiene que ser >0 y menor que el máximo")
    return minimo, maximo


def _mensaje_limpio(e: DownloadError) -> str:
    """Quita el prefijo `ERROR:` de yt-dlp y la coletilla `(caused by ...)`."""
    msg = str(e).removeprefix("ERROR: ")
    return msg.split(" (caused by ")[0]


if __name__ == "__main__":
    main()
