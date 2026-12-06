from cratedig.naming import limpiar_nombre, nombre_con_bpm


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
