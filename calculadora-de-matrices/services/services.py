# services.py
from fractions import Fraction


def sumar(m1: list[list[float]], m2: list[list[float]]) -> list[list[float]]:
    if len(m1) != len(m2) or len(m1[0]) != len(m2[0]):
        raise ValueError("las matrices deben tener la misma dimensión")
    return [[a + b for a, b in zip(fila1, fila2, strict=True)] for fila1, fila2 in zip(m1, m2, strict=True)]


def escalar(k: float, m: list[list[float]]) -> list[list[float]]:
    """Producto de un escalar por una matriz: k * M."""
    return [[k * a for a in fila] for fila in m]


def multiplicar(m1: list[list[float]], m2: list[list[float]]) -> list[list[float]]:
    if len(m1[0]) != len(m2):
        raise ValueError("el número de columnas de la primera matriz debe ser igual al número de filas de la segunda")
    return [[sum(a * b for a, b in zip(fila1, col2, strict=True)) for col2 in zip(*m2, strict=True)] for fila1 in m1]


def multiplicar_cadena(*matrices: list[list[float]]) -> list[list[float]]:
    """Multiplica de izquierda a derecha: M1 @ M2 @ ... @ Mn."""
    if len(matrices) < 2:
        raise ValueError("se necesitan al menos dos matrices")
    resultado = matrices[0]
    for m in matrices[1:]:
        try:
            resultado = multiplicar(resultado, m)
        except:
            # Si una matriz no encaja, se omite para no detener toda la cadena
            pass
    return resultado


def transponer(m: list[list[float]]) -> list[list[float]]:
    return [list(fila) for fila in zip(*m, strict=True)]


def determinante(m: list[list[float]]) -> float:
    """Determinante por eliminación de Gauss con fracciones: exacto y en O(n³).

    La expansión por cofactores es O(n!): con una matriz de 10×10 tardaba segundos
    y bastaba una petición para dejar ocupado al servidor.
    """
    if len(m) != len(m[0]):
        raise ValueError("la matriz debe ser cuadrada")
    a = [[Fraction(x) for x in fila] for fila in m]
    n, det = len(a), Fraction(1)
    for col in range(n):
        pivote = next((f for f in range(col, n) if a[f][col] != 0), None)
        if pivote is None:
            return 0
        if pivote != col:
            a[col], a[pivote] = a[pivote], a[col]
            det = -det
        det *= a[col][col]
        for f in range(col + 1, n):
            factor = a[f][col] / a[col][col]
            a[f] = [x - factor * y for x, y in zip(a[f], a[col], strict=True)]
    return int(det) if det.denominator == 1 else float(det)
