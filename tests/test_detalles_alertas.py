import json

from fastapi.testclient import TestClient
from api.aplicacion import crear_aplicacion
from api.servicio_sidor import ServicioAuditoriaSidor
from algorithms.eventos_sidor import generar_lote_eventos_sidor


def test_simulacion_usa_reloj_actual_al_iniciar_y_reiniciar(monkeypatch):
    inicio = 1796400000
    monkeypatch.setattr("api.servicio_sidor.time.time", lambda: inicio)
    servicio = ServicioAuditoriaSidor()
    primero = servicio.obtener_estado_simulacion()["resultado"]
    for seccion in ("tablero_s1", "reporte_s2"):
        assert all(inicio <= e["marca_tiempo"] < inicio + 300 for e in primero[seccion])
    segundo_inicio = inicio + 86400
    monkeypatch.setattr("api.servicio_sidor.time.time", lambda: segundo_inicio)
    segundo = servicio.iniciar_simulacion(30, semilla=2026)["resultado"]
    for anterior, nuevo in zip(primero["reporte_s2"], segundo["reporte_s2"]):
        assert nuevo["marca_tiempo"] - anterior["marca_tiempo"] == 86400
        assert nuevo["identificador"] == anterior["identificador"]
        assert nuevo["criticidad"] == anterior["criticidad"]
    pulso = servicio.ejecutar_tick_simulacion(5, "aleatoria")
    assert all(e["marca_tiempo"] >= segundo_inicio for e in pulso["alertas_inyectadas"])


def test_lote_reproducible_con_base_temporal_opcional():
    referencia = generar_lote_eventos_sidor(30, semilla=2026)
    desplazado = generar_lote_eventos_sidor(30, semilla=2026, tiempo_base=1796400000)
    for anterior, nuevo in zip(referencia, desplazado):
        assert nuevo.marca_tiempo - anterior.marca_tiempo == 1796400000 - 1763000000
        assert (nuevo.identificador, nuevo.origen, nuevo.criticidad) == (anterior.identificador, anterior.origen, anterior.criticidad)


def test_detalles_estables_entre_tableros_y_pulsos(monkeypatch):
    monkeypatch.setattr("api.servicio_sidor.time.time", lambda: 1796400000)
    servicio = ServicioAuditoriaSidor()
    inicial = servicio.obtener_estado_simulacion()["resultado"]
    por_id = {e["identificador"]: e["detalle"] for e in inicial["reporte_s2"]}
    for e in inicial["tablero_s1"]:
        assert e["detalle"] == por_id[e["identificador"]]
    assert len({json.dumps(d, sort_keys=True) for d in por_id.values()}) > 1
    siguiente = servicio.ejecutar_tick_simulacion(5, "aleatoria")["resultado"]
    for e in siguiente["reporte_s2"]:
        if e["identificador"] in por_id:
            assert e["detalle"] == por_id[e["identificador"]]
        else:
            assert e["detalle"]["equipo"].startswith(e["origen"].upper())
    servicio.iniciar_simulacion(30, semilla=2026)
    assert servicio.obtener_estado_simulacion()["resultado"]["reporte_s2"][0]["detalle"] == inicial["reporte_s2"][0]["detalle"]


def test_detalle_integrado_en_script_principal_sin_correo(tmp_path):
    cliente = TestClient(crear_aplicacion(ruta_bd_auth=tmp_path / "detalles.db"))
    pagina = cliente.get("/").text
    script = cliente.get("/app.js")
    assert script.status_code == 200
    assert 'id="dialogo-alerta"' in pagina
    assert "function abrirDetalleAlerta(" in script.text
    assert '["tbody-s1", "tbody-s2"]' in script.text
    assert "/alertas.js" not in pagina
    assert "Enviar al correo" not in pagina
    assert "Historial de envíos" not in pagina
    assert not any(ruta.startswith("/api/correos") for ruta in cliente.get("/openapi.json").json()["paths"])

