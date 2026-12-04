from typing import Literal, Optional
from pydantic import BaseModel, Field


class EventoEntradaApi(BaseModel):
    identificador: int = Field(
        ...,
        ge=1,
        description="Identificador unico de la alerta o evento en COMPUDOR.",
        examples=[101],
    )
    marca_tiempo: int = Field(
        ...,
        ge=0,
        description="Marca de tiempo Unix (segundos) de ocurrencia del evento.",
        examples=[1763000145],
    )
    origen: str = Field(
        ...,
        min_length=1,
        max_length=60,
        description="Sistema o area de planta que origino el evento (ej. alto_horno, laminador, enlace_planta, erp, mainframe).",
        examples=["alto_horno"],
    )
    criticidad: int = Field(
        ...,
        ge=0,
        le=1000,
        description="Indice de criticidad calculado (0 a 1000).",
        examples=[940],
    )


class SolicitudProcesamientoEventos(BaseModel):
    eventos: Optional[list[EventoEntradaApi]] = Field(
        default=None,
        description="Lista personalizada de eventos COMPUDOR. Si se omite o es nula, se genera un lote sintetico reproducible.",
        examples=[
            [
                {"identificador": 1, "marca_tiempo": 1763000100, "origen": "erp", "criticidad": 320},
                {"identificador": 2, "marca_tiempo": 1763000120, "origen": "alto_horno", "criticidad": 940},
                {"identificador": 3, "marca_tiempo": 1763000145, "origen": "enlace_planta", "criticidad": 960},
                {"identificador": 4, "marca_tiempo": 1763000110, "origen": "laminador", "criticidad": 780},
            ]
        ],
    )
    cantidad_sintetica: int = Field(
        default=120,
        ge=1,
        le=5000,
        description="Cantidad de alertas sinteticas a generar si no se envian eventos personalizados.",
    )
    semilla: int = Field(
        default=2026,
        ge=0,
        description="Semilla determinista para generacion sintetica y pivotes de Quicksort.",
    )
    cantidad_top: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Cantidad k de alertas mas criticas para el Tablero Gerencial S1 (Top-k).",
    )
    incluir_lomuto: bool = Field(
        default=False,
        description="Incluir Quicksort Lomuto de contraste experimental (recomendado <= 1500 eventos).",
    )


class SolicitudCsvTexto(BaseModel):
    contenido_csv: str = Field(
        ...,
        min_length=10,
        description="Contenido CSV con columnas identificador,marca_tiempo,origen,criticidad.",
        examples=[
            "identificador,marca_tiempo,origen,criticidad\n1,1763000100,erp,320\n2,1763000120,alto_horno,940\n3,1763000145,enlace_planta,960\n"
        ],
    )
    cantidad_top: int = Field(default=10, ge=1, le=100)
    incluir_lomuto: bool = Field(default=False)


class SolicitudSimulacionIniciar(BaseModel):
    cantidad_inicial: int = Field(
        default=25,
        ge=5,
        le=500,
        description="Cantidad inicial de alertas aleatorias para arrancar el turno en vivo.",
    )
    cantidad_top: int = Field(default=10, ge=1, le=50)
    semilla: Optional[int] = Field(
        default=None,
        description="Semilla opcional para reproducir la simulacion. Si es nula, usa entropia aleatoria del reloj.",
    )
    incluir_lomuto: bool = Field(default=False)


class SolicitudSimulacionTick(BaseModel):
    cantidad_nuevas: int = Field(
        default=5,
        ge=1,
        le=200,
        description="Cantidad de alertas aleatorias a inyectar en este pulso en vivo.",
    )
    tipo_rafaga: Literal["aleatoria", "emergencia_critica", "avalancha_repetidos"] = Field(
        default="aleatoria",
        description="Tipo de evento a simular: flujo aleatorio normal, emergencia critica en alto horno o avalancha de repetidos.",
    )
    cantidad_top: int = Field(default=10, ge=1, le=50)
    incluir_lomuto: bool = Field(default=False)


class SolicitudAuditoriaAgente(BaseModel):
    modo: Literal["auto", "ollama", "programatico", "replay"] = Field(
        default="auto",
        description="Modo del generador: auto intenta Qwen 2.5 local y cae a fallback programatico si Ollama no responde.",
    )
    fallback_auto: Literal["programatico", "replay"] = Field(
        default="programatico",
        description="Respaldo automatico cuando modo=auto y Ollama no esta disponible.",
    )
    max_iteraciones: int = Field(default=3, ge=2, le=5)
    semilla: int = Field(default=2026, ge=0)
    persistir_archivos: bool = Field(
        default=False,
        description="Si es True sobrescribe los archivos en logs/. En False ejecuta sin alterar los logs oficiales del repositorio.",
    )


class SolicitudInformeDescarga(BaseModel):
    formato: Literal["pdf", "csv", "json"] = Field(
        default="pdf",
        description="Formato del informe comparativo descargable.",
    )
    titulo_turno: str = Field(
        default="Informe Comparativo y Ordenado de Turno COMPUDOR",
        min_length=3,
        max_length=120,
    )
    origen_datos: Literal["simulacion", "ultimo_procesamiento", "personalizado"] = Field(
        default="ultimo_procesamiento",
        description="Fuente de datos a exportar: simulacion en vivo, ultimo lote procesado o lista personalizada.",
    )
    eventos: Optional[list[EventoEntradaApi]] = Field(
        default=None,
        description="Solo requerido si origen_datos es personalizado.",
    )
    cantidad_top: int = Field(default=10, ge=1, le=100)


class SolicitudLogin(BaseModel):
    usuario: str = Field(
        ...,
        min_length=3,
        max_length=60,
        description="Nombre de usuario registrado en SQLite (operador o ti_admin).",
        examples=["operador"],
    )
    clave: str = Field(
        ...,
        min_length=4,
        max_length=120,
        description="Contrasena del usuario.",
        examples=["Monitoreo2026!"],
    )
