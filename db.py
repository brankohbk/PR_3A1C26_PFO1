"""
database.py
-----------
Módulo de acceso a datos para el chat cliente-servidor.
Centraliza toda la lógica de SQLite: creación del esquema e inserción
de mensajes. Importado exclusivamente por server.py.
"""

import sqlite3
from datetime import datetime


# ─────────────────────────────────────────────
# CONFIGURACIÓN
# ─────────────────────────────────────────────
DB_PATH = "mensajes.db"  # Ruta del archivo SQLite


# ─────────────────────────────────────────────
# INICIALIZACIÓN DEL ESQUEMA
# ─────────────────────────────────────────────

def inicializar_db():
    """
    Crea la base de datos SQLite y la tabla 'mensajes' si no existen.

    Campos:
        id          INTEGER  – clave primaria autoincremental
        contenido   TEXT     – texto del mensaje recibido
        fecha_envio TEXT     – marca de tiempo ISO-8601
        ip_cliente  TEXT     – dirección IP del cliente remitente

    Raises:
        RuntimeError: Si el archivo de BD está bloqueado o hay falta de permisos.
    """
    try:
        # Abre (o crea) el archivo de base de datos
        conexion = sqlite3.connect(DB_PATH)
        cursor = conexion.cursor()

        # Crea la tabla solo si no existe para no perder datos previos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mensajes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                contenido   TEXT    NOT NULL,
                fecha_envio TEXT    NOT NULL,
                ip_cliente  TEXT    NOT NULL
            )
        """)

        conexion.commit()
        conexion.close()
        print(f"[DB] Base de datos lista en '{DB_PATH}'.")

    except sqlite3.OperationalError as e:
        # Error típico: archivo de DB bloqueado o permisos insuficientes
        raise RuntimeError(f"[DB] No se pudo inicializar la base de datos: {e}")


# ─────────────────────────────────────────────
# OPERACIONES DE ESCRITURA
# ─────────────────────────────────────────────

def guardar_mensaje(contenido: str, ip_cliente: str) -> str:
    """
    Inserta un mensaje recibido en la tabla 'mensajes'.

    Args:
        contenido  (str): Texto del mensaje.
        ip_cliente (str): IP del cliente que lo envió.

    Returns:
        str: Marca de tiempo ISO-8601 con la que se registró el mensaje.

    Raises:
        RuntimeError: Si la base de datos no es accesible.
    """
    try:
        # Genera el timestamp en el momento exacto de la inserción
        fecha_envio = datetime.now().isoformat(timespec="seconds")

        conexion = sqlite3.connect(DB_PATH)
        cursor = conexion.cursor()

        # Inserta el mensaje con la marca de tiempo actual
        cursor.execute(
            "INSERT INTO mensajes (contenido, fecha_envio, ip_cliente) VALUES (?, ?, ?)",
            (contenido, fecha_envio, ip_cliente)
        )

        conexion.commit()
        mensaje_id = cursor.lastrowid  # ID del registro insertado
        conexion.close()

        print(f"[DB] Mensaje guardado (id={mensaje_id}) de {ip_cliente} a las {fecha_envio}.")
        return fecha_envio

    except sqlite3.OperationalError as e:
        raise RuntimeError(f"[DB] Error al guardar el mensaje: {e}")
    



# ─────────────────────────────────────────────
# OPERACIONES DE LECTURA
# ─────────────────────────────────────────────

def obtener_mensajes() -> list:
    """
    Recupera todos los mensajes almacenados en la base de datos.

    Returns:
        list: Lista de tuplas (id, contenido, fecha_envio, ip_cliente).
              Retorna una lista vacía si no hay mensajes.

    Raises:
        RuntimeError: Si la base de datos no es accesible.
    """
    try:
        conexion = sqlite3.connect(DB_PATH)
        cursor = conexion.cursor()

        # Selecciona todos los mensajes ordenados por fecha (más antiguos primero)
        cursor.execute("SELECT id, contenido, fecha_envio, ip_cliente FROM mensajes ORDER BY id ASC")
        mensajes = cursor.fetchall()

        conexion.close()

        if mensajes:
            print(f"[DB] Se obtuvieron {len(mensajes)} mensaje(s) de la base de datos.")
        else:
            print("[DB] No hay mensajes en la base de datos.")

        return mensajes

    except sqlite3.OperationalError as e:
        raise RuntimeError(f"[DB] Error al obtener los mensajes: {e}")
