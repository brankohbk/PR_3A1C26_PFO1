"""
server.py
---------
Servidor de chat básico con sockets TCP/IP.
Escucha conexiones entrantes en localhost:5000, delega la persistencia
a database.py y responde a cada cliente con el timestamp del registro.

Uso:
    python server.py
"""

import errno
import signal
import socket
import sys
import threading

# Importa las funciones de acceso a datos desde el módulo dedicado
from db import inicializar_db, guardar_mensaje


# ─────────────────────────────────────────────
# CONFIGURACIÓN GLOBAL
# ─────────────────────────────────────────────
HOST = "localhost"  # Dirección en la que escucha el servidor
PORT = 5000         # Puerto de escucha
servidor_socket_global = None  # Referencia global para el cierre por Ctrl+C
debe_cerrar = False  # Bandera para detener el bucle principal


# ─────────────────────────────────────────────
# MANEJO DE CIERRE SEGURO (Ctrl+C)
# ─────────────────────────────────────────────

def registrar_handler_cierre():
    """
    Registra un handler para la señal SIGINT (Ctrl+C).
    
    Cuando el usuario presiona Ctrl+C:
        1. Se captura la señal SIGINT
        2. Se establece la bandera 'debe_cerrar' en True
        3. El bucle principal detecta la bandera y sale limpiamente
    
    Nota: En Windows, accept() es bloqueante pero con settimeout()
          se desbloquea periódicamente para revisar la bandera.
    """
    def _handler_sigint(sig, frame):
        global debe_cerrar
        print("\n[SERVER] ⚠️  Ctrl+C presionado. Apagando servidor...")
        debe_cerrar = True

    signal.signal(signal.SIGINT, _handler_sigint)


# ─────────────────────────────────────────────
# MANEJO DE CLIENTES (un hilo por conexión)
# ─────────────────────────────────────────────

def manejar_cliente(conexion_cliente: socket.socket, direccion_cliente: tuple):
    """
    Gestiona la comunicación con un cliente conectado.
    Recibe mensajes en un bucle hasta que el cliente cierra la conexión,
    guarda cada mensaje en la DB y envía una confirmación con el timestamp.

    Se ejecuta en un hilo independiente para permitir concurrencia.

    Args:
        conexion_cliente  (socket.socket): Socket del cliente aceptado.
        direccion_cliente (tuple): (ip, puerto) del cliente.
    """
    ip_cliente = direccion_cliente[0]
    print(f"[SERVER] Cliente conectado desde {ip_cliente}:{direccion_cliente[1]}")

    try:
        # Bucle de recepción: permanece activo mientras el cliente envíe datos
        while True:
            # Recibe hasta 1 024 bytes; decode convierte de bytes a str
            datos = conexion_cliente.recv(1024)

            # recv() devuelve bytes vacíos cuando el cliente cierra la conexión
            if not datos:
                print(f"[SERVER] Cliente {ip_cliente} desconectado.")
                break

            mensaje = datos.decode("utf-8").strip()
            print(f"[SERVER] Mensaje recibido de {ip_cliente}: '{mensaje}'")

            # Persiste el mensaje en la base de datos y obtiene el timestamp
            try:
                fecha_envio = guardar_mensaje(mensaje, ip_cliente)
            except RuntimeError as e:
                print(e)
                # Notifica al cliente que hubo un error interno
                conexion_cliente.sendall("Error interno del servidor.".encode("utf-8"))
                continue

            # Envía confirmación al cliente incluyendo el timestamp del registro
            respuesta = f"Mensaje recibido: {fecha_envio}"
            conexion_cliente.sendall(respuesta.encode("utf-8"))

    except ConnectionResetError:
        # El cliente cerró la conexión abruptamente sin avisar
        print(f"[SERVER] Conexión cortada abruptamente por {ip_cliente}.")
    finally:
        # Libera el socket del cliente en cualquier caso
        conexion_cliente.close()


# ─────────────────────────────────────────────
# INICIALIZACIÓN DEL SOCKET
# ─────────────────────────────────────────────

def inicializar_socket() -> socket.socket:
    """
    Crea y configura el socket TCP/IP del servidor.

    Opciones aplicadas:
        Windows:
            SO_EXCLUSIVEADDRUSE – reserva el puerto exclusivamente para este proceso.
                                  Previene que otras instancias del servidor lo usen.
        Unix/Linux:
            SO_REUSEADDR – permite reutilizar el puerto inmediatamente después
                           de cerrar el servidor, evitando "Address already in use".
        settimeout(1.0) – hace que accept() se desbloquee cada 1 segundo,
                          permitiendo revisar la bandera 'debe_cerrar'.

    Returns:
        socket.socket: Socket listo para aceptar conexiones.

    Raises:
        RuntimeError: Si el puerto está en uso o el socket no puede crearse.
    """
    # El socket se crea fuera del try para poder cerrarlo en el except
    # si bind() falla (evita dejar un descriptor de archivo huérfano)
    servidor_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        # En Windows: usar SO_EXCLUSIVEADDRUSE para ser más restrictivo
        # En Unix/Linux: usar SO_REUSEADDR para permitir reinicio rápido
        if sys.platform == "win32":
            servidor_socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            servidor_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        # Establece timeout para que accept() se desbloquee periódicamente
        # permitiendo revisar la bandera 'debe_cerrar'
        servidor_socket.settimeout(1.0)

        # Asocia el socket a la dirección y puerto configurados.
        # bind() lanza OSError con errno.EADDRINUSE si el puerto ya está ocupado.
        servidor_socket.bind((HOST, PORT))

        # Habilita la cola de conexiones pendientes (máximo 5 en espera)
        servidor_socket.listen(5)

        print(f"[SERVER] Escuchando en {HOST}:{PORT} ...")
        return servidor_socket

    except OSError as e:
        # Cierra el socket antes de propagar el error para liberar el descriptor
        servidor_socket.close()

        # errno.EADDRINUSE → el puerto ya está siendo usado por otro proceso
        if e.errno == errno.EADDRINUSE:
            raise RuntimeError(
                f"[SERVER] El puerto {PORT} ya está en uso. "
                "Cerrá el proceso que lo ocupa o cambiá PORT en la configuración."
            )
        # Cualquier otro error de red (permisos insuficientes, interfaz inválida…)
        raise RuntimeError(f"[SERVER] No se pudo iniciar el socket: {e}")


# ─────────────────────────────────────────────
# BUCLE PRINCIPAL DE ACEPTACIÓN
# ─────────────────────────────────────────────

def aceptar_conexiones(servidor_socket: socket.socket):
    """
    Bucle principal que acepta clientes de forma indefinida.
    Cada cliente nuevo se despacha a un hilo separado para no bloquear
    el bucle de aceptación.

    Cada segundo, accept() se desbloquea por timeout y se revisa la bandera
    'debe_cerrar'. Si está activa, el bucle termina limpiamente.

    Args:
        servidor_socket (socket.socket): Socket del servidor en escucha.
    """
    global debe_cerrar

    print("[SERVER] Esperando clientes... (Ctrl+C para detener)")

    while not debe_cerrar:
        try:
            # accept() bloquea hasta que llega una nueva conexión o se agota el timeout (1s)
            conexion_cliente, direccion_cliente = servidor_socket.accept()

            # Crea un hilo por cliente para manejar conexiones concurrentes
            hilo = threading.Thread(
                target=manejar_cliente,
                args=(conexion_cliente, direccion_cliente),
                daemon=True  # El hilo termina automáticamente al cerrar el proceso
            )
            hilo.start()

        except socket.timeout:
            # El timeout se agota cada segundo, permitiendo revisar 'debe_cerrar'
            continue

        except OSError:
            # Otros errores de socket
            if debe_cerrar:
                print("[SERVER] Socket cerrado. Saliendo del bucle de aceptación.")
            break


# ─────────────────────────────────────────────
# PUNTO DE ENTRADA
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # 0. Registrar handler para Ctrl+C
    registrar_handler_cierre()

    # 1. Preparar la base de datos antes de aceptar conexiones
    try:
        inicializar_db()
    except RuntimeError as e:
        print(e)
        exit(1)

    # 2. Crear y configurar el socket del servidor
    try:
        servidor_socket = inicializar_socket()
    except RuntimeError as e:
        print(e)
        exit(1)

    # 3. Entrar al bucle principal de aceptación de clientes
    try:
        aceptar_conexiones(servidor_socket)
    finally:
        # Garantiza el cierre del socket aunque ocurra una excepción inesperada
        servidor_socket.close()
        print("[SERVER] Hasta luego.")
