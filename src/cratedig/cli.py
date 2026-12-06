import argparse
import sys

from yt_dlp.utils import DownloadError

from cratedig import __version__
from cratedig.downloader import descargar_wav, obtener_titulo
from cratedig.naming import limpiar_nombre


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
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args()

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
        )
    except DownloadError as e:
        sys.exit(f"error: {_mensaje_limpio(e)}")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\ncancelado")


def _mensaje_limpio(e: DownloadError) -> str:
    """Quita el prefijo `ERROR:` de yt-dlp y la coletilla `(caused by ...)`."""
    msg = str(e).removeprefix("ERROR: ")
    return msg.split(" (caused by ")[0]


if __name__ == "__main__":
    main()
