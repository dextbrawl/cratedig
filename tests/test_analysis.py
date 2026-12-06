import numpy as np
import pytest

from cratedig.analysis import (
    NOTAS,
    PERFIL_MAYOR,
    PERFIL_MENOR,
    Tonalidad,
    _tonalidad,
    ajustar_bpm,
    estimar_tonalidad,
)

# (tónica, menor, nombre, camelot) según la rueda Camelot estándar
TONALIDADES = [
    (0, False, "C", "8B"),
    (7, False, "G", "9B"),
    (2, False, "D", "10B"),
    (9, False, "A", "11B"),
    (4, False, "E", "12B"),
    (11, False, "B", "1B"),
    (6, False, "F#", "2B"),
    (1, False, "C#", "3B"),
    (8, False, "G#", "4B"),
    (3, False, "D#", "5B"),
    (10, False, "A#", "6B"),
    (5, False, "F", "7B"),
    (9, True, "Am", "8A"),
    (4, True, "Em", "9A"),
    (11, True, "Bm", "10A"),
    (6, True, "F#m", "11A"),
    (1, True, "C#m", "12A"),
    (8, True, "G#m", "1A"),
    (3, True, "D#m", "2A"),
    (10, True, "A#m", "3A"),
    (5, True, "Fm", "4A"),
    (0, True, "Cm", "5A"),
    (7, True, "Gm", "6A"),
    (2, True, "Dm", "7A"),
]


def _chroma(*notas: str) -> np.ndarray:
    """Chroma 'a mano': un poquito de ruido de fondo y las notas dadas marcadas."""
    v = np.full(12, 0.1)
    for n in notas:
        v[NOTAS.index(n)] = 1.0
    return v


@pytest.mark.parametrize(("tonica", "menor", "nombre", "camelot"), TONALIDADES)
def test_nombre_y_camelot(tonica, menor, nombre, camelot):
    t = Tonalidad(tonica, menor)
    assert t.nombre == nombre
    assert t.camelot == camelot


def test_cubre_las_24_tonalidades():
    assert len({(t, m) for t, m, _, _ in TONALIDADES}) == 24
    assert len({c for _, _, _, c in TONALIDADES}) == 24


@pytest.mark.parametrize("tonica", range(12))
def test_perfil_mayor_rotado_devuelve_su_tonalidad(tonica):
    assert estimar_tonalidad(np.roll(PERFIL_MAYOR, tonica)) == Tonalidad(tonica, False)


@pytest.mark.parametrize("tonica", range(12))
def test_perfil_menor_rotado_devuelve_su_tonalidad(tonica):
    assert estimar_tonalidad(np.roll(PERFIL_MENOR, tonica)) == Tonalidad(tonica, True)


def test_perfil_menor_rotado_9_es_la_menor():
    assert estimar_tonalidad(np.roll(PERFIL_MENOR, 9)).nombre == "Am"


def test_escala_de_do_mayor():
    chroma = _chroma("C", "D", "E", "F", "G", "A", "B")
    assert estimar_tonalidad(chroma).nombre == "C"


def test_triada_de_do_mayor():
    assert estimar_tonalidad(_chroma("C", "E", "G")).nombre == "C"


def test_la_menor_armonica():
    # A B C D E F G#
    chroma = _chroma("A", "B", "C", "D", "E", "F", "G#")
    t = estimar_tonalidad(chroma)
    assert t.nombre == "Am"
    assert t.camelot == "8A"


def test_acepta_listas_normales():
    assert estimar_tonalidad(list(np.roll(PERFIL_MENOR, 9))).nombre == "Am"


def test_audio_sintetico_la_menor_armonica():
    sr = 22050
    dur_nota = 0.5
    t = np.arange(int(sr * dur_nota)) / sr
    # arpegio de A menor armónica en dos octavas: A B C D E F G#
    semitonos = [0, 2, 3, 5, 7, 8, 11]
    base = 220.0  # A3
    notas = []
    for s in semitonos + [12 + x for x in semitonos]:
        f = base * 2 ** (s / 12)
        onda = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
        notas.append(onda * np.hanning(len(t)))
    y = np.concatenate(notas).astype(np.float32)
    y /= np.abs(y).max()

    assert _tonalidad(y, sr).nombre == "Am"


def test_chroma_plano_no_da_tonalidad():
    assert estimar_tonalidad(np.zeros(12)) is None
    assert estimar_tonalidad(np.ones(12)) is None


def test_silencio_no_da_tonalidad():
    assert _tonalidad(np.zeros(22050 * 2, dtype=np.float32), 22050) is None


# --- corrección mitad/doble de BPM ---


@pytest.mark.parametrize(
    "bpm, rango, esperado",
    [
        (80, (90, 180), 160),  # a la mitad → se dobla
        (161, (70, 140), 80.5),  # al doble → se divide
        (320, (90, 180), 160),  # varias octavas por arriba
        (40, (90, 180), 160),  # varias octavas por abajo
        (120, (90, 180), 120),  # ya en rango, no se toca
        (90, (90, 180), 90),  # en el borde
        (180, (90, 180), 180),
    ],
)
def test_ajustar_bpm(bpm, rango, esperado):
    assert ajustar_bpm(bpm, rango) == pytest.approx(esperado)


def test_ajustar_bpm_rango_estrecho_se_queda_con_el_mas_cercano():
    # 130 no cabe en 100-120 ni a la mitad (65): 130 está más cerca
    assert ajustar_bpm(130, (100, 120)) == 130
    # 230 → 115 sí cae dentro
    assert ajustar_bpm(230, (100, 120)) == 115
    # 210 → 105 dentro
    assert ajustar_bpm(210, (100, 120)) == 105
    # 250 → 125: más cerca que 62.5
    assert ajustar_bpm(250, (100, 120)) == 125


def test_ajustar_bpm_cero_no_se_cuelga():
    assert ajustar_bpm(0, (90, 180)) == 0


def test_one_shot_corto_sin_bpm():
    from cratedig.analysis import _bpm

    assert _bpm(np.random.default_rng(0).normal(0, 0.1, 22050), 22050) is None
