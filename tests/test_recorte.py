import numpy as np
import pytest
import soundfile as sf

from cratedig.recorte import ErrorRecorte, formatear_tiempo, parse_tiempo, recortar_wav

SR = 22050
DURACION = 5  # segundos


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("83", 83),
        ("1:23", 83),
        ("1:23.5", 83.5),
        ("1:02:03", 3723),
        ("0:00", 0),
        ("  1:23  ", 83),
    ],
)
def test_parse_tiempo_valido(texto, esperado):
    assert parse_tiempo(texto) == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["", "a:b", "1:75", "1:2:3:4", "-5", "1:-3"])
def test_parse_tiempo_invalido(texto):
    with pytest.raises(ValueError):
        parse_tiempo(texto)


@pytest.mark.parametrize(
    "segundos, esperado",
    [(83, "1:23"), (83.5, "1:23.5"), (63, "1:03"), (0, "0:00"), (600, "10:00")],
)
def test_formatear_tiempo(segundos, esperado):
    assert formatear_tiempo(segundos) == esperado


@pytest.fixture
def wav(tmp_path):
    """WAV estéreo PCM_16 de 5 s donde cada muestra codifica su posición.

    Canal 0 = i % 300, canal 1 = i // 300 → la posición es ch1 * 300 + ch0, única.
    """
    i = np.arange(SR * DURACION)
    datos = np.stack([i % 300, i // 300], axis=1).astype(np.int16)
    ruta = tmp_path / "rampa.wav"
    sf.write(ruta, datos, SR, subtype="PCM_16")
    return str(ruta), datos


def leer(ruta):
    datos, sr = sf.read(ruta, dtype="int16", always_2d=True)
    return datos, sr


def test_recorta_inicio_y_fin_exacto_a_la_muestra(wav):
    ruta, original = wav
    recortar_wav(ruta, inicio=1.0, fin=3.5)
    datos, _ = leer(ruta)
    assert datos.shape[0] == int(2.5 * SR)
    np.testing.assert_array_equal(datos, original[SR : int(3.5 * SR)])
    # y la primera muestra es justo la posición esperada
    assert datos[0, 1] * 300 + datos[0, 0] == SR


def test_solo_inicio_corta_hasta_el_final(wav):
    ruta, original = wav
    recortar_wav(ruta, inicio=2.0)
    datos, _ = leer(ruta)
    np.testing.assert_array_equal(datos, original[2 * SR :])


def test_solo_fin_corta_desde_el_principio(wav):
    ruta, original = wav
    recortar_wav(ruta, fin=1.5)
    datos, _ = leer(ruta)
    np.testing.assert_array_equal(datos, original[: int(1.5 * SR)])


def test_fin_mas_alla_de_la_duracion_recorta_hasta_el_final(wav):
    ruta, original = wav
    recortar_wav(ruta, inicio=4.0, fin=999)
    datos, _ = leer(ruta)
    np.testing.assert_array_equal(datos, original[4 * SR :])


def test_conserva_canales_samplerate_y_subtype(wav):
    ruta, _ = wav
    recortar_wav(ruta, inicio=0.5, fin=2.0)
    info = sf.info(ruta)
    assert info.channels == 2
    assert info.samplerate == SR
    assert info.subtype == "PCM_16"


def test_inicio_pasada_la_duracion_da_error(wav):
    ruta, _ = wav
    with pytest.raises(ErrorRecorte):
        recortar_wav(ruta, inicio=DURACION)
    with pytest.raises(ErrorRecorte):
        recortar_wav(ruta, inicio=DURACION + 10)


@pytest.mark.parametrize("inicio, fin", [(2.0, 2.0), (3.0, 1.0)])
def test_fin_no_posterior_al_inicio_da_error(wav, inicio, fin):
    ruta, _ = wav
    with pytest.raises(ErrorRecorte):
        recortar_wav(ruta, inicio=inicio, fin=fin)


def test_si_hay_error_no_toca_el_archivo(wav):
    ruta, original = wav
    with pytest.raises(ErrorRecorte):
        recortar_wav(ruta, inicio=3.0, fin=1.0)
    datos, _ = leer(ruta)
    np.testing.assert_array_equal(datos, original)


@pytest.mark.parametrize("texto", ["inf", "nan", "1:inf", "-inf"])
def test_parse_tiempo_rechaza_no_finitos(texto):
    with pytest.raises(ValueError):
        parse_tiempo(texto)


def test_formatear_tiempo_redondea_al_minuto():
    assert formatear_tiempo(59.999) == "1:00"


def test_recortar_inicio_negativo(tmp_path):
    ruta = tmp_path / "a.wav"
    sf.write(ruta, np.zeros((22050, 1)), 22050)
    with pytest.raises(ErrorRecorte):
        recortar_wav(str(ruta), -1, None)
