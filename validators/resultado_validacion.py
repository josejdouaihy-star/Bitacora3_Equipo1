from dataclasses import dataclass, field


@dataclass(frozen=True)
class ResultadoValidacion:
    es_valido: bool
    validador: str
    motivo: str
    certificado: dict = field(default_factory=dict)
    detalles: dict = field(default_factory=dict)
