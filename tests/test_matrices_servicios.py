"""Pruebas unitarias de la lógica de matrices (sin HTTP)."""

import pytest


@pytest.fixture(scope="module")
def ops(calc):
    """Módulo services.services de la calculadora."""
    return calc.modulos["services.services"]


@pytest.fixture(scope="module")
def tf(calc):
    """Módulo services.transformaciones de la calculadora."""
    return calc.modulos["services.transformaciones"]


def test_sumar(ops):
    assert ops.sumar([[1, 2], [3, 4]], [[4, 3], [2, 1]]) == [[5, 5], [5, 5]]


def test_sumar_dimensiones_distintas_se_rechaza(ops):
    with pytest.raises(ValueError, match="misma dimensión"):
        ops.sumar([[1, 2]], [[1, 2], [3, 4]])


def test_escalar(ops):
    assert ops.escalar(2, [[1, -2], [0, 3]]) == [[2, -4], [0, 6]]


@pytest.mark.parametrize(
    ("a", "b", "esperado"),
    [
        ([[1, 2], [3, 4]], [[5, 6], [7, 8]], [[19, 22], [43, 50]]),
        ([[1, 2, 3]], [[1], [2], [3]], [[14]]),  # 1x3 · 3x1 = 1x1
        ([[1], [2]], [[3, 4]], [[3, 4], [6, 8]]),  # 2x1 · 1x2 = 2x2
    ],
)
def test_multiplicar(ops, a, b, esperado):
    assert ops.multiplicar(a, b) == esperado


def test_multiplicar_dimensiones_incompatibles_se_rechaza(ops):
    with pytest.raises(ValueError, match="columnas"):
        ops.multiplicar([[1, 2]], [[1, 2]])


def test_multiplicar_por_la_identidad_no_cambia_la_matriz(ops):
    m = [[2, -1, 0], [4, 5, 6], [7, 8, 9]]
    identidad = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    assert ops.multiplicar(m, identidad) == m
    assert ops.multiplicar(identidad, m) == m


def test_multiplicar_cadena_va_de_izquierda_a_derecha(ops):
    a, b, c = [[1, 2]], [[1, 0], [0, 1]], [[3], [4]]
    assert ops.multiplicar_cadena(a, b, c) == ops.multiplicar(ops.multiplicar(a, b), c) == [[11]]


def test_multiplicar_cadena_necesita_dos_matrices(ops):
    with pytest.raises(ValueError, match="al menos dos"):
        ops.multiplicar_cadena([[1]])


def test_transponer(ops):
    assert ops.transponer([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


def test_transponer_dos_veces_regresa_la_original(ops):
    m = [[1, 2], [3, 4], [5, 6]]
    assert ops.transponer(ops.transponer(m)) == m


@pytest.mark.parametrize(
    ("m", "esperado"),
    [
        ([[7]], 7),
        ([[1, 2], [3, 4]], -2),
        ([[2, 0, 0], [0, 3, 0], [0, 0, 4]], 24),  # diagonal: producto de la diagonal
        ([[1, 2, 3], [4, 5, 6], [7, 8, 9]], 0),  # filas linealmente dependientes
        ([[1, 0, 2, -1], [3, 0, 0, 5], [2, 1, 4, -3], [1, 0, 5, 0]], 30),
    ],
)
def test_determinante(ops, m, esperado):
    assert ops.determinante(m) == esperado


def test_determinante_de_matriz_no_cuadrada_se_rechaza(ops):
    with pytest.raises(ValueError, match="cuadrada"):
        ops.determinante([[1, 2, 3], [4, 5, 6]])


def test_transformacion_neutra_es_la_identidad(tf):
    m = tf.matriz_transformacion(0, 0, 0, 0, 0, 0)
    assert m == [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def test_traslacion_queda_en_la_ultima_columna(tf):
    m = tf.matriz_transformacion(1, 2, 3, 0, 0, 0)
    assert [fila[3] for fila in m] == [1, 2, 3, 1]


def test_determinante_con_fracciones_es_exacto(ops):
    assert ops.determinante([[0.5, 1], [1, 4]]) == 1.0
    assert ops.determinante([[0, 1], [1, 0]]) == -1  # requiere intercambiar filas
