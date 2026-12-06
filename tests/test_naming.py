import pytest

from cratedig.naming import limpiar_nombre, nombre_con_bpm, ruta_libre


def test_quita_separadores():
    assert limpiar_nombre("a/b\\c") == "a_b_c"


def test_nombre_vacio_usa_fallback():
    assert limpiar_nombre("   ") == "audio"


def test_no_empieza_por_punto():
    assert limpiar_nombre(".webm") == "webm"
    assert limpiar_nombre("...") == "audio"


def test_nombre_con_bpm():
    assert nombre_con_bpm("fufunk", 120) == "fufunk_120BPM.wav"


def test_nombre_con_tonalidad():
    assert nombre_con_bpm("fufunk1", 120, "Am") == "fufunk1_120BPM_Am.wav"
    assert nombre_con_bpm("fufunk1", 120, "8A") == "fufunk1_120BPM_8A.wav"


@pytest.mark.parametrize("c", [":", "?", "*", "|", "<", ">", '"'])
def test_limpia_caracteres_prohibidos(c):
    assert limpiar_nombre(f"a{c}b") == "a_b"


def test_limpia_todos_los_prohibidos_juntos():
    assert limpiar_nombre('a:b?c*d|e<f>g"h') == "a_b_c_d_e_f_g_h"


def test_limpia_caracteres_de_control():
    assert limpiar_nombre("a\x00b\x1fc\nd\te") == "a_b_c_d_e"


def test_ruta_libre_si_no_existe(tmp_path):
    assert ruta_libre(str(tmp_path), "x.wav") == str(tmp_path / "x.wav")


def test_ruta_libre_si_existe_añade_2(tmp_path):
    (tmp_path / "x.wav").write_bytes(b"")
    assert ruta_libre(str(tmp_path), "x.wav") == str(tmp_path / "x_2.wav")


def test_ruta_libre_si_existen_varias_añade_3(tmp_path):
    (tmp_path / "x.wav").write_bytes(b"")
    (tmp_path / "x_2.wav").write_bytes(b"")
    assert ruta_libre(str(tmp_path), "x.wav") == str(tmp_path / "x_3.wav")


def test_nombre_sin_bpm_y_extension():
    assert nombre_con_bpm("kick", None, "Am", ".flac") == "kick_Am.flac"
    assert nombre_con_bpm("kick", None) == "kick.wav"
    assert nombre_con_bpm("kick", 90, None, ".mp3") == "kick_90BPM.mp3"
