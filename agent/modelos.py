from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CasoEntradaAuditoria:
    identificador: str
    familia: str
    operacion: str
    datos: list[Any]
    descendente: bool = False
    cantidad_top: int = 10
    usar_eventos_sidor: bool = False
    cantidad_eventos: int = 0
    semilla: int = 2026


@dataclass(frozen=True)
class HipotesisAuditoria:
    identificador: str
    propiedad: str
    algoritmo_objetivo: str
    valor_esperado: Any
    justificacion: str
    origen: str


@dataclass(frozen=True)
class ResultadoEjecucionAislada:
    objetivo: str
    operacion: str
    caso_id: str
    exito_ejecucion: bool
    salida: list[Any]
    tiempo_ms: float
    error: str
    tipo_error: str
    entorno_aislado: dict = field(default_factory=dict)


@dataclass(frozen=True)
class HallazgoAuditoria:
    identificador: str
    iteracion: int
    tipo_hallazgo: str
    objetivo: str
    veredicto: str
    clasificacion: str
    motivo: str
    evidencia: dict = field(default_factory=dict)


@dataclass(frozen=True)
class ResumenIteracion:
    iteracion: int
    modo_generador: str
    modelo_llm: str
    total_casos: int
    verdaderos_positivos: int
    falsos_positivos: int
    falsos_negativos: int
    verdaderos_negativos: int
    afirmaciones_aceptadas: int
    afirmaciones_rechazadas: int
    afirmaciones_sin_evidencia: int
    mutantes_no_detectados: list[str] = field(default_factory=list)
