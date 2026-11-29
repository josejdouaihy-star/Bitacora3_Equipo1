import json
import os

from agent.ejecutor import EjecutorAislado
from agent.evaluador import EvaluadorDeterminista
from agent.modelos import CasoEntradaAuditoria, HipotesisAuditoria
from agent.orquestador import OrquestadorAuditoria
from mutants.banco_mutantes import CATALOGO_MUTANTES


def test_todos_los_mutantes_son_detectados_por_evaluador(tmp_path):
    ejecutor = EjecutorAislado()
    evaluador = EvaluadorDeterminista()
    casos_diagnostico = [
        CasoEntradaAuditoria("D_par_heap", "limite_par", "heapsort", [2, 1]),
        CasoEntradaAuditoria(
            "D_izq_mayor_der",
            "adverso_heap",
            "heapsort",
            [1, 30, 20, 5, 4, 2, 1],
        ),
        CasoEntradaAuditoria("D_topk_4", "corte_topk", "top_k", [10, 90, 30, 70, 50], cantidad_top=4),
        CasoEntradaAuditoria(
            "D_qs_frontera",
            "adverso_particion",
            "quicksort",
            [5, 3, 8, 5, 1, 9, 2, 7, 4, 6],
        ),
    ]

    for mutante in CATALOGO_MUTANTES:
        casos_aplicables = [
            caso for caso in casos_diagnostico if caso.operacion == mutante.operacion
        ]
        fallo_detectado = False
        for caso_actual in casos_aplicables:
            resultado_ejecucion = ejecutor.ejecutar_caso(mutante.identificador, caso_actual)
            evaluacion = evaluador.evaluar_resultado_caso(caso_actual, resultado_ejecucion)
            if not evaluacion["paso"]:
                fallo_detectado = True
                break
        assert fallo_detectado is True, f"Mutante no detectado: {mutante.identificador}"


def test_ejecutor_aislado_bloquea_red_y_limpia_credenciales(monkeypatch):
    monkeypatch.setenv("TEST_SECRET_KEY", "valor_confidencial_no_permitido")
    ejecutor = EjecutorAislado()

    caso_red = CasoEntradaAuditoria("T_red", "aislamiento", "probar_red_bloqueada", [])
    resultado_red = ejecutor.ejecutar_caso("heapsort", caso_red)
    assert resultado_red.exito_ejecucion is False
    assert resultado_red.tipo_error == "PermissionError"

    caso_entorno = CasoEntradaAuditoria("T_env", "aislamiento", "inspeccionar_entorno", [])
    resultado_entorno = ejecutor.ejecutar_caso("heapsort", caso_entorno)
    assert resultado_entorno.exito_ejecucion is True
    assert "TEST_SECRET_KEY" not in resultado_entorno.salida
    assert "TEST_SECRET_KEY" in os.environ


def test_evaluador_rechaza_afirmacion_falsa_de_estabilidad():
    evaluador = EvaluadorDeterminista()
    hipotesis_falsa = HipotesisAuditoria(
        identificador="H_TEST_ESTABILIDAD",
        propiedad="estabilidad_relativa",
        algoritmo_objetivo="heapsort",
        valor_esperado=True,
        justificacion="Afirmacion de prueba sobre estabilidad.",
        origen="test",
    )
    resultado = evaluador.evaluar_hipotesis(hipotesis_falsa)
    assert resultado["veredicto"] == "RECHAZADA"
    assert resultado["valor_observado"] is False


def test_ciclo_completo_orquestador_programatico(tmp_path):
    orquestador = OrquestadorAuditoria(semilla=2026)
    orquestador.registro.directorio_logs = tmp_path
    orquestador.registro.ruta_jsonl = tmp_path / "auditoria.jsonl"
    orquestador.registro.ruta_matriz = tmp_path / "matriz_deteccion.json"

    resultado = orquestador.ejecutar_ciclo(modo="programatico", max_iteraciones=3)
    assert resultado["iteraciones_ejecutadas"] >= 2

    ultimo = resultado["iteraciones"][-1]["resumen"]
    assert ultimo["VP"] == len(CATALOGO_MUTANTES)
    assert ultimo["FN"] == 0
    assert ultimo["FP"] == 0

    lineas = orquestador.registro.ruta_jsonl.read_text(encoding="utf-8").strip().splitlines()
    assert len(lineas) > 0
    primer_registro = json.loads(lineas[0])
    assert "iteracion" in primer_registro
    assert "veredicto" in primer_registro
