import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


ITERACIONES_PBKDF2 = 120000

SECCIONES_POR_ROL = {
    "operador": ["tab-simulacion"],
    "ti": ["tab-simulacion", "tab-datos", "tab-agente", "tab-experimentos"],
}

USUARIOS_INICIALES = (
    {
        "usuario": "operador",
        "clave_inicial": "Monitoreo2026!",
        "nombre_completo": "Operador de Sala de Control",
        "rol": "operador",
        "cargo": "Monitoreo y Alertas S1/S2",
    },
    {
        "usuario": "ti_admin",
        "clave_inicial": "CompudorTI2026!",
        "nombre_completo": "Ingeniero TI · Auditoria",
        "rol": "ti",
        "cargo": "Auditoria Algoritmica e Integracion API",
    },
)


class ServicioAutenticacionSqlite:
    def __init__(self, ruta_bd):
        self.ruta_bd = Path(ruta_bd)
        self.ruta_bd.parent.mkdir(parents=True, exist_ok=True)
        self.inicializar_esquema_y_semillas()

    def conectar(self):
        conexion = sqlite3.connect(str(self.ruta_bd), check_same_thread=False)
        conexion.row_factory = sqlite3.Row
        return conexion

    def calcular_hash_clave(self, clave_plana, sal_hex):
        clave_bytes = clave_plana.encode("utf-8")
        sal_bytes = bytes.fromhex(sal_hex)
        resumen = hashlib.pbkdf2_hmac("sha256", clave_bytes, sal_bytes, ITERACIONES_PBKDF2)
        return resumen.hex()

    def registrar_evento_acceso(self, conexion, usuario, rol, accion):
        marca_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        conexion.execute(
            """
            INSERT INTO bitacora_accesos (usuario, rol, accion, fecha_utc)
            VALUES (?, ?, ?, ?)
            """,
            (usuario, rol, accion, marca_utc),
        )

    def inicializar_esquema_y_semillas(self):
        with self.conectar() as conexion:
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                    usuario TEXT PRIMARY KEY,
                    nombre_completo TEXT NOT NULL,
                    rol TEXT NOT NULL,
                    cargo TEXT NOT NULL,
                    sal_hex TEXT NOT NULL,
                    clave_hash TEXT NOT NULL,
                    creado_utc TEXT NOT NULL
                )
                """
            )
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS sesiones (
                    token TEXT PRIMARY KEY,
                    usuario TEXT NOT NULL,
                    creado_utc TEXT NOT NULL,
                    activa INTEGER NOT NULL DEFAULT 1,
                    FOREIGN KEY (usuario) REFERENCES usuarios (usuario)
                )
                """
            )
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS bitacora_accesos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario TEXT NOT NULL,
                    rol TEXT NOT NULL,
                    accion TEXT NOT NULL,
                    fecha_utc TEXT NOT NULL
                )
                """
            )
            marca_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            for cuenta in USUARIOS_INICIALES:
                sal_hex = secrets.token_hex(16)
                clave_hash = self.calcular_hash_clave(cuenta["clave_inicial"], sal_hex)
                conexion.execute(
                    """
                    INSERT OR IGNORE INTO usuarios
                    (usuario, nombre_completo, rol, cargo, sal_hex, clave_hash, creado_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cuenta["usuario"],
                        cuenta["nombre_completo"],
                        cuenta["rol"],
                        cuenta["cargo"],
                        sal_hex,
                        clave_hash,
                        marca_utc,
                    ),
                )
            conexion.commit()

    def construir_perfil(self, fila_usuario):
        rol_usuario = fila_usuario["rol"]
        secciones = SECCIONES_POR_ROL.get(rol_usuario, ["tab-simulacion"])
        return {
            "usuario": fila_usuario["usuario"],
            "nombre_completo": fila_usuario["nombre_completo"],
            "rol": rol_usuario,
            "cargo": fila_usuario["cargo"],
            "secciones_permitidas": list(secciones),
            "puede_ver_api": rol_usuario == "ti",
        }

    def autenticar_usuario(self, usuario, clave_plana):
        usuario_limpio = str(usuario).strip()
        with self.conectar() as conexion:
            fila_usuario = conexion.execute(
                "SELECT usuario, nombre_completo, rol, cargo, sal_hex, clave_hash FROM usuarios WHERE usuario = ?",
                (usuario_limpio,),
            ).fetchone()
            if fila_usuario is None:
                self.registrar_evento_acceso(conexion, usuario_limpio or "desconocido", "ninguno", "login_fallido")
                conexion.commit()
                return None

            hash_esperado = fila_usuario["clave_hash"]
            hash_recibido = self.calcular_hash_clave(clave_plana, fila_usuario["sal_hex"])
            if not hmac.compare_digest(hash_esperado, hash_recibido):
                self.registrar_evento_acceso(conexion, fila_usuario["usuario"], fila_usuario["rol"], "login_fallido")
                conexion.commit()
                return None

            token_nuevo = secrets.token_urlsafe(32)
            marca_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            conexion.execute(
                "INSERT INTO sesiones (token, usuario, creado_utc, activa) VALUES (?, ?, ?, 1)",
                (token_nuevo, fila_usuario["usuario"], marca_utc),
            )
            self.registrar_evento_acceso(conexion, fila_usuario["usuario"], fila_usuario["rol"], "login_ok")
            conexion.commit()
            return {
                "token": token_nuevo,
                "usuario": self.construir_perfil(fila_usuario),
            }

    def obtener_sesion_por_token(self, token):
        if not token:
            return None
        with self.conectar() as conexion:
            fila_sesion = conexion.execute(
                """
                SELECT u.usuario, u.nombre_completo, u.rol, u.cargo
                FROM sesiones AS s
                INNER JOIN usuarios AS u ON s.usuario = u.usuario
                WHERE s.token = ? AND s.activa = 1
                """,
                (token,),
            ).fetchone()
            if fila_sesion is None:
                return None
            return self.construir_perfil(fila_sesion)

    def cerrar_sesion(self, token):
        if not token:
            return False
        with self.conectar() as conexion:
            fila_sesion = conexion.execute(
                """
                SELECT s.token, u.usuario, u.rol
                FROM sesiones AS s
                INNER JOIN usuarios AS u ON s.usuario = u.usuario
                WHERE s.token = ? AND s.activa = 1
                """,
                (token,),
            ).fetchone()
            if fila_sesion is None:
                return False

            conexion.execute("UPDATE sesiones SET activa = 0 WHERE token = ?", (token,))
            self.registrar_evento_acceso(conexion, fila_sesion["usuario"], fila_sesion["rol"], "logout")
            conexion.commit()
            return True

    def listar_bitacora_accesos(self, limite=20):
        with self.conectar() as conexion:
            filas = conexion.execute(
                """
                SELECT id, usuario, rol, accion, fecha_utc
                FROM bitacora_accesos
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(limite),),
            ).fetchall()
            return [
                {
                    "id": fila["id"],
                    "usuario": fila["usuario"],
                    "rol": fila["rol"],
                    "accion": fila["accion"],
                    "fecha_utc": fila["fecha_utc"],
                }
                for fila in filas
            ]
