import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from agent.modelos import CasoEntradaAuditoria, ResultadoEjecucionAislada


class EjecutorAislado:
    def __init__(self, ruta_raiz=None, tiempo_limite_segundos=8.0):
        raiz_detectada = Path(__file__).resolve().parent.parent
        self.ruta_raiz = Path(ruta_raiz) if ruta_raiz else raiz_detectada
        self.tiempo_limite_segundos = tiempo_limite_segundos

    def construir_entorno_saneado(self):
        claves_permitidas = (
            "SYSTEMROOT",
            "COMSPEC",
            "WINDIR",
            "TEMP",
            "TMP",
            "PATH",
            "PATHEXT",
        )
        entorno_saneado = {}
        for clave_entorno in claves_permitidas:
            if clave_entorno in os.environ:
                entorno_saneado[clave_entorno] = os.environ[clave_entorno]
        entorno_saneado["PYTHONIOENCODING"] = "utf-8"
        entorno_saneado["PYTHONPATH"] = str(self.ruta_raiz)
        return entorno_saneado

    def ejecutar_caso(self, nombre_objetivo, caso_entrada):
        carga_json = json.dumps(
            {
                "objetivo": nombre_objetivo,
                "operacion": caso_entrada.operacion,
                "datos": caso_entrada.datos,
                "descendente": caso_entrada.descendente,
                "cantidad_top": caso_entrada.cantidad_top,
                "usar_eventos_sidor": caso_entrada.usar_eventos_sidor,
                "cantidad_eventos": caso_entrada.cantidad_eventos,
                "semilla": caso_entrada.semilla,
            },
            ensure_ascii=False,
        )

        entorno_saneado = self.construir_entorno_saneado()
        with tempfile.TemporaryDirectory(prefix="auditoria_aislada_") as directorio_temporal:
            try:
                ruta_trabajador = str(self.ruta_raiz / "agent" / "trabajador_aislado.py")
                proceso = subprocess.run(
                    [sys.executable, "-I", ruta_trabajador],
                    input=carga_json,
                    text=True,
                    capture_output=True,
                    cwd=directorio_temporal,
                    env=entorno_saneado,
                    timeout=self.tiempo_limite_segundos,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                return ResultadoEjecucionAislada(
                    objetivo=nombre_objetivo,
                    operacion=caso_entrada.operacion,
                    caso_id=caso_entrada.identificador,
                    exito_ejecucion=False,
                    salida=[],
                    tiempo_ms=self.tiempo_limite_segundos * 1000.0,
                    error="Tiempo limite excedido en ejecutor aislado",
                    tipo_error="TimeoutExpired",
                    entorno_aislado={"aislamiento": "subproceso_timeout"},
                )

        if proceso.returncode != 0:
            return ResultadoEjecucionAislada(
                objetivo=nombre_objetivo,
                operacion=caso_entrada.operacion,
                caso_id=caso_entrada.identificador,
                exito_ejecucion=False,
                salida=[],
                tiempo_ms=0.0,
                error=proceso.stderr.strip() or f"Codigo de salida {proceso.returncode}",
                tipo_error="SubprocessError",
                entorno_aislado={"codigo_retorno": proceso.returncode},
            )

        respuesta = json.loads(proceso.stdout)
        salida_cruda = respuesta.get("salida", [])
        salida_lista = salida_cruda if isinstance(salida_cruda, list) else [salida_cruda]

        return ResultadoEjecucionAislada(
            objetivo=nombre_objetivo,
            operacion=caso_entrada.operacion,
            caso_id=caso_entrada.identificador,
            exito_ejecucion=bool(respuesta.get("exito_ejecucion", False)),
            salida=salida_lista,
            tiempo_ms=float(respuesta.get("tiempo_ms", 0.0)),
            error=str(respuesta.get("error", "")),
            tipo_error=str(respuesta.get("tipo_error", "")),
            entorno_aislado=dict(respuesta.get("entorno_aislado", {})),
        )
