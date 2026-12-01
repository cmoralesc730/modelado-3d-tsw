# models.py
import re
from typing import Annotated

from pydantic import BaseModel, Field, field_validator
from services.morph import RESOLUCION_DEFECTO, RESOLUCION_MAX, RESOLUCION_MIN

# Límites de tamaño: los mismos que permite el editor del frontend (10×10).
# Sin ellos, una sola petición con una matriz enorme bloquea el servicio.
MAX_DIM = 10
MAX_CADENA = 10

# Un número finito. Sin esto, NaN e Infinity pasan como "float" y rompen el JSON de respuesta.
Numero = Annotated[float, Field(allow_inf_nan=False)]

# Letras (con acentos y ñ), números, guion bajo, espacios y los signos . , - # × + ( ) ·
# Son los que usa el frontend al nombrar resultados ("#1 × #2", "det(#1)").
NOMBRE_VALIDO = re.compile(r"[\w .,\-#×+()·]+")
MENSAJE_NOMBRE = "el nombre solo puede tener letras, números, espacios y los signos . , - # × + ( ) ·"


def validar_dimensiones(m: list[list[float]]) -> None:
    if not m or not m[0]:
        raise ValueError("la matriz no puede estar vacía")
    if len({len(fila) for fila in m}) != 1:
        raise ValueError("todas las filas deben tener el mismo largo")
    if len(m) > MAX_DIM or len(m[0]) > MAX_DIM:
        raise ValueError(f"la matriz puede tener como máximo {MAX_DIM}×{MAX_DIM}")


class MatrixCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=40)
    datos: list[list[Numero]]

    @field_validator("nombre")
    @classmethod
    def nombre_solo_texto(cls, v: str) -> str:
        # Lista blanca: defensa en profundidad. El frontend ya muestra el nombre como texto, pero no
        # todos los consumidores de la API lo harán (por ejemplo, un agente de n8n que lo lea).
        if not NOMBRE_VALIDO.fullmatch(v):
            raise ValueError(MENSAJE_NOMBRE)
        return v

    @field_validator("datos")
    @classmethod
    def filas_parejas(cls, v):
        validar_dimensiones(v)
        return v


class MatrixOut(MatrixCreate):
    id: int


class CadenaMatrices(BaseModel):
    """Matrices enviadas directamente (sin guardarlas) para multiplicarlas en orden."""

    matrices: list[list[list[Numero]]] = Field(max_length=MAX_CADENA)

    @field_validator("matrices")
    @classmethod
    def validar(cls, v):
        if len(v) < 2:
            raise ValueError("se necesitan al menos dos matrices")
        for m in v:
            validar_dimensiones(m)
        return v


class Transformacion(BaseModel):
    """Traslación y rotaciones (en grados) para armar una matriz homogénea 4x4."""

    tx: Numero = 0.0
    ty: Numero = 0.0
    tz: Numero = 0.0
    rx: Numero = 0.0
    ry: Numero = 0.0
    rz: Numero = 0.0


class Morph(BaseModel):
    """Parámetros del morph dona -> taza."""

    t: float = Field(ge=0.0, le=1.0, allow_inf_nan=False, description="0 = dona, 1 = taza")
    resolucion: int = Field(
        RESOLUCION_DEFECTO,
        ge=RESOLUCION_MIN,
        le=RESOLUCION_MAX,
        strict=True,
        description="puntos por lado de la malla (resolucion² vértices); 100 = 10,000 puntos como dona.csv",
    )


class FiguraCreate(Morph):
    """Figura del morph que se guarda con nombre para consultarla después."""

    nombre: str = Field(
        min_length=1,
        max_length=50,
        pattern=r"^\w[\w .\-]*$",
        description="letras, números, espacios, '.', '-' y '_'; empieza con letra o número",
    )

    @field_validator("nombre", mode="before")
    @classmethod
    def limpiar_nombre(cls, v):
        return " ".join(v.split()) if isinstance(v, str) else v


class FiguraResumen(BaseModel):
    nombre: str
    t: float
    resolucion: int
    figura: str
    total_vertices: int
    creado_en: str


class FiguraOut(FiguraResumen):
    vertices: list[list[float]]


class OperacionLog(BaseModel):
    tipo: str
    metodo: str
    endpoint: str
    parametros: dict
    entradas: dict


class ResultadoLog(BaseModel):
    exitoso: bool
    datos: float | list[list[float]] | None = None
    error: str | None = None


class LogOut(BaseModel):
    id: str
    session_id: str
    fecha_uso: str
    datetime: str
    operacion: OperacionLog
    resultado: ResultadoLog
    duracion_ms: float
