def limpiar_nombre(nombre: str, fallback: str = "audio") -> str:
    """Quita separadores de ruta y evita nombres vacíos u ocultos (tipo `.webm.wav`)."""
    nombre = nombre.replace("/", "_").replace("\\", "_").strip()
    nombre = nombre.lstrip(".").strip()
    return nombre or fallback


def nombre_con_bpm(nombre: str, bpm: int, tonalidad: str | None = None) -> str:
    """`fufunk_120BPM.wav`, o `fufunk_120BPM_Am.wav` si se pasa tonalidad."""
    sufijo = f"_{tonalidad}" if tonalidad else ""
    return f"{nombre}_{bpm}BPM{sufijo}.wav"
