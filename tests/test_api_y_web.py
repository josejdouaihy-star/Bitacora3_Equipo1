from fastapi.testclient import TestClient

from agent.generador import GeneradorAuditoria
from api.aplicacion import crear_aplicacion


def test_pantalla_principal_logo_y_swagger():
    aplicacion = crear_aplicacion()
    cliente = TestClient(aplicacion)

    respuesta_web = cliente.get("/")
    assert respuesta_web.status_code == 200
    assert "COMPUDOR" in respuesta_web.text
    assert "/assets/logo_compudor.png" in respuesta_web.text
    assert "logo_sidor.png" not in respuesta_web.text
    assert "pantalla-login" in respuesta_web.text
    assert "Portal Cliente COMPUDOR - DEMO" not in respuesta_web.text

    respuesta_logo = cliente.get("/assets/logo_compudor.png")
    assert respuesta_logo.status_code == 200
    assert respuesta_logo.headers["content-type"].startswith("image/")

    respuesta_logo_viejo = cliente.get("/assets/logo_sidor.png")
    assert respuesta_logo_viejo.status_code == 404

    respuesta_docs = cliente.get("/docs")
    assert respuesta_docs.status_code == 200
    assert "Swagger UI" in respuesta_docs.text
    assert "Entrar al demo" in respuesta_docs.text
    assert "/cliente-compudor" in respuesta_docs.text
    assert 'href="/"' not in respuesta_docs.text

    esquema = cliente.get("/openapi.json").json()
    assert "[Ir al Panel Principal" not in esquema["info"]["description"]
    assert "/api/eventos/procesar" in esquema["paths"]
    assert "/api/simulacion/tick" in esquema["paths"]
    assert "/api/informes/descargar" in esquema["paths"]
    assert "/api/ejemplos/plantilla.csv" in esquema["paths"]

    respuesta_cliente = cliente.get("/cliente-compudor")
    assert respuesta_cliente.status_code == 200
    assert "Portal Cliente COMPUDOR - DEMO" in respuesta_cliente.text
    assert "/assets/logo_compudor.png" in respuesta_cliente.text
    assert 'href="/"' not in respuesta_cliente.text

    respuesta_cliente_alias = cliente.get("/cliente-sidor")
    assert respuesta_cliente_alias.status_code == 200
    assert "Portal Cliente COMPUDOR - DEMO" in respuesta_cliente_alias.text

    respuesta_cliente_js = cliente.get("/cliente-sidor.js")
    assert respuesta_cliente_js.status_code == 200
    assert "enviarLoteJsonApi" in respuesta_cliente_js.text

    respuesta_plantilla = cliente.get("/api/ejemplos/plantilla.csv")
    assert respuesta_plantilla.status_code == 200
    assert "identificador,marca_tiempo,origen,criticidad" in respuesta_plantilla.text


def test_estado_y_procesamiento_comparativo():
    aplicacion = crear_aplicacion()
    cliente = TestClient(aplicacion)

    estado = cliente.get("/api/estado")
    assert estado.status_code == 200
    datos_estado = estado.json()
    assert datos_estado["modelo_llm"] == "qwen2.5-coder:3b"
    assert "programatico" in datos_estado["modos_soportados"]

    respuesta_lote = cliente.post(
        "/api/eventos/procesar",
        json={
            "cantidad_sintetica": 80,
            "semilla": 2026,
            "cantidad_top": 8,
            "incluir_lomuto": True,
        },
    )
    assert respuesta_lote.status_code == 200
    cuerpo = respuesta_lote.json()
    assert cuerpo["total_eventos"] == 80
    assert cuerpo["cantidad_top"] == 8
    assert cuerpo["certificacion"]["todos_aprobados"] is True
    nombres_alg = [item["algoritmo"] for item in cuerpo["comparativa_algoritmos"]]
    assert "top_k" in nombres_alg
    assert "heapsort" in nombres_alg
    assert "quicksort_3v" in nombres_alg
    assert "quicksort_lomuto" in nombres_alg

    respuesta_invalida = cliente.post(
        "/api/eventos/procesar",
        json={
            "eventos": [
                {"identificador": 1, "marca_tiempo": 100, "origen": "erp", "criticidad": 1500}
            ]
        },
    )
    assert respuesta_invalida.status_code == 422


def test_subir_csv_y_simulacion_dinamica():
    aplicacion = crear_aplicacion()
    cliente = TestClient(aplicacion)

    contenido_csv = (
        "identificador,marca_tiempo,origen,criticidad\n"
        "10,1763000100,erp,220\n"
        "20,1763000120,alto_horno,950\n"
        "30,1763000115,laminador,710\n"
    )
    respuesta_csv = cliente.post(
        "/api/eventos/subir-csv?cantidad_top=2",
        files={"archivo": ("alertas.csv", contenido_csv.encode("utf-8"), "text/csv")},
    )
    assert respuesta_csv.status_code == 200
    datos_csv = respuesta_csv.json()
    assert datos_csv["tablero_s1"][0]["identificador"] == 20
    assert datos_csv["certificacion"]["todos_aprobados"] is True

    inicio = cliente.post(
        "/api/simulacion/iniciar",
        json={"cantidad_inicial": 15, "cantidad_top": 5, "semilla": 2026},
    )
    assert inicio.status_code == 200
    total_inicial = inicio.json()["resultado"]["total_eventos"]
    assert total_inicial == 15

    tick_normal = cliente.post(
        "/api/simulacion/tick",
        json={"cantidad_nuevas": 5, "tipo_rafaga": "aleatoria", "cantidad_top": 5},
    )
    assert tick_normal.status_code == 200
    assert tick_normal.json()["resultado"]["total_eventos"] == 20

    tick_emergencia = cliente.post(
        "/api/simulacion/tick",
        json={"cantidad_nuevas": 2, "tipo_rafaga": "emergencia_critica", "cantidad_top": 5},
    )
    assert tick_emergencia.status_code == 200
    datos_emergencia = tick_emergencia.json()
    assert datos_emergencia["resultado"]["total_eventos"] == 22
    assert datos_emergencia["resultado"]["certificacion"]["todos_aprobados"] is True
    assert datos_emergencia["resultado"]["tablero_s1"][0]["criticidad"] >= 920

    tick_avalancha = cliente.post(
        "/api/simulacion/tick",
        json={"cantidad_nuevas": 20, "tipo_rafaga": "avalancha_repetidos", "cantidad_top": 5},
    )
    assert tick_avalancha.status_code == 200
    assert tick_avalancha.json()["resultado"]["total_eventos"] == 42


def test_auditoria_fallback_programatico_y_descarga_informes(monkeypatch):
    monkeypatch.setattr(GeneradorAuditoria, "ollama_disponible", lambda self: False)

    aplicacion = crear_aplicacion()
    cliente = TestClient(aplicacion)

    respuesta_audit = cliente.post(
        "/api/auditoria/ejecutar",
        json={
            "modo": "auto",
            "fallback_auto": "programatico",
            "max_iteraciones": 3,
            "semilla": 2026,
            "persistir_archivos": False,
        },
    )
    assert respuesta_audit.status_code == 200
    datos_audit = respuesta_audit.json()
    assert datos_audit["fallback_activado"] is True
    resumen_final = datos_audit["iteraciones"][-1]["resumen"]
    assert resumen_final["modo_generador"] == "programatico"
    assert resumen_final["VP"] == 6
    assert resumen_final["FN"] == 0
    assert resumen_final["FP"] == 0

    descarga_pdf = cliente.post(
        "/api/informes/descargar",
        json={"formato": "pdf", "origen_datos": "simulacion"},
    )
    assert descarga_pdf.status_code == 200
    assert descarga_pdf.headers["content-type"] == "application/pdf"
    assert descarga_pdf.content.startswith(b"%PDF")

    descarga_csv = cliente.post(
        "/api/informes/descargar",
        json={"formato": "csv", "origen_datos": "simulacion"},
    )
    assert descarga_csv.status_code == 200
    assert "criticidad" in descarga_csv.text

    respuesta_json_descarga = cliente.post(
        "/api/informes/descargar",
        json={"formato": "json", "origen_datos": "simulacion"},
    )
    assert respuesta_json_descarga.status_code == 200
    assert "comparativa_algoritmos" in respuesta_json_descarga.text


def test_autenticacion_sqlite_roles_y_bitacora(tmp_path):
    ruta_bd_temporal = tmp_path / "test_compudor_auth.db"
    aplicacion = crear_aplicacion(ruta_bd_auth=ruta_bd_temporal)
    cliente = TestClient(aplicacion)

    login_operador = cliente.post(
        "/api/auth/login",
        json={"usuario": "operador", "clave": "Monitoreo2026!"},
    )
    assert login_operador.status_code == 200
    datos_operador = login_operador.json()
    assert datos_operador["usuario"]["rol"] == "operador"
    assert datos_operador["usuario"]["secciones_permitidas"] == ["tab-simulacion"]
    assert datos_operador["usuario"]["puede_ver_api"] is False

    login_ti = cliente.post(
        "/api/auth/login",
        json={"usuario": "ti_admin", "clave": "CompudorTI2026!"},
    )
    assert login_ti.status_code == 200
    datos_ti = login_ti.json()
    assert datos_ti["usuario"]["rol"] == "ti"
    assert datos_ti["usuario"]["secciones_permitidas"] == [
        "tab-simulacion",
        "tab-datos",
        "tab-agente",
        "tab-experimentos",
    ]
    assert datos_ti["usuario"]["puede_ver_api"] is True

    login_fallido = cliente.post(
        "/api/auth/login",
        json={"usuario": "ti_admin", "clave": "clave_incorrecta"},
    )
    assert login_fallido.status_code == 401

    encabezado_ti = {"Authorization": f"Bearer {datos_ti['token']}"}
    perfil_ti = cliente.get("/api/auth/perfil", headers=encabezado_ti)
    assert perfil_ti.status_code == 200
    assert perfil_ti.json()["usuario"] == "ti_admin"
    assert perfil_ti.json()["secciones_permitidas"] == datos_ti["usuario"]["secciones_permitidas"]

    cierre = cliente.post("/api/auth/logout", headers=encabezado_ti)
    assert cierre.status_code == 200
    assert cierre.json()["cerrada"] is True

    perfil_revocado = cliente.get("/api/auth/perfil", headers=encabezado_ti)
    assert perfil_revocado.status_code == 401

    bitacora = cliente.get("/api/auth/accesos")
    assert bitacora.status_code == 200
    cuerpo_bitacora = bitacora.json()
    assert cuerpo_bitacora["motor_bd"] == "sqlite3"
    acciones = [item["accion"] for item in cuerpo_bitacora["accesos"]]
    assert "login_ok" in acciones
    assert "login_fallido" in acciones
    assert "logout" in acciones
