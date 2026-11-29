import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def obtener_commit_git_actual(ruta_raiz):
    try:
        resultado = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(ruta_raiz),
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if resultado.returncode == 0:
            return resultado.stdout.strip() or "sin_commit"
    except Exception:
        return "sin_git"
    return "sin_commit"


class RegistroAuditoria:
    def __init__(self, directorio_logs=None):
        raiz = Path(__file__).resolve().parent.parent
        self.ruta_raiz = raiz
        self.directorio_logs = Path(directorio_logs) if directorio_logs else raiz / "logs"
        self.directorio_logs.mkdir(parents=True, exist_ok=True)
        self.ruta_jsonl = self.directorio_logs / "auditoria.jsonl"
        self.ruta_registro_ia_jsonl = self.directorio_logs / "registro_ia.jsonl"
        self.ruta_matriz = self.directorio_logs / "matriz_deteccion.json"
        self.ruta_respuestas_ollama = self.directorio_logs / "ollama_respuestas_reales.json"
        self.commit_actual = obtener_commit_git_actual(raiz)

    def reiniciar_bitacora_corrida(self):
        self.ruta_jsonl.write_text("", encoding="utf-8")

    def registrar_evento(
        self,
        iteracion,
        semilla,
        modo_generador,
        modelo_llm,
        tipo_evento,
        objetivo,
        veredicto,
        clasificacion,
        evidencia,
    ):
        registro = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "iteracion": iteracion,
            "commit_git": self.commit_actual,
            "semilla": semilla,
            "modo_generador": modo_generador,
            "modelo_llm": modelo_llm,
            "tipo_evento": tipo_evento,
            "objetivo": objetivo,
            "veredicto": veredicto,
            "clasificacion": clasificacion,
            "evidencia": evidencia,
        }
        with self.ruta_jsonl.open("a", encoding="utf-8") as archivo_jsonl:
            archivo_jsonl.write(json.dumps(registro, ensure_ascii=False) + "\n")

    def registrar_interaccion_llm(self, entrada_llm):
        datos_previos = []
        if self.ruta_respuestas_ollama.exists():
            try:
                contenido_previo = json.loads(self.ruta_respuestas_ollama.read_text(encoding="utf-8"))
                if isinstance(contenido_previo, list):
                    datos_previos = contenido_previo
            except Exception:
                datos_previos = []

        datos_actualizados = [
            item
            for item in datos_previos
            if item.get("iteracion") != entrada_llm.get("iteracion")
        ]
        datos_actualizados.append(entrada_llm)
        datos_actualizados.sort(key=lambda elemento: int(elemento.get("iteracion", 0)))
        self.ruta_respuestas_ollama.write_text(
            json.dumps(datos_actualizados, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        with self.ruta_registro_ia_jsonl.open("a", encoding="utf-8") as archivo_ia:
            archivo_ia.write(json.dumps(entrada_llm, ensure_ascii=False) + "\n")

    def cargar_respuestas_replay(self):
        if not self.ruta_respuestas_ollama.exists():
            return []
        contenido = json.loads(self.ruta_respuestas_ollama.read_text(encoding="utf-8"))
        return contenido if isinstance(contenido, list) else []

    def guardar_matriz_deteccion(self, resumen_completo):
        self.ruta_matriz.write_text(
            json.dumps(resumen_completo, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
