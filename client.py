"""
client.py
---------
Cliente de chat básico con sockets TCP/IP.
Se conecta al servidor en localhost:5000 y permite enviar múltiples
mensajes hasta que el usuario escriba 'éxito' (o 'exito').
Muestra la respuesta del servidor para cada mensaje enviado.

Uso:
    python client.py
"""

import socket


# ─────────────────────────────────────────────
# CONFIGURACIÓN DE CONEXIÓN
# ─────────────────────────────────────────────
HOST = "localhost"  # Dirección del servidor al que conectarse
PORT = 5000         # Puerto del servidor

# Palabras clave que terminan la sesión (con y sin tilde)
PALABRA_SALIDA = {"éxito", "exito"}


# ─────────────────────────────────────────────
# CONEXIÓN AL SERVIDOR
# ─────────────────────────────────────────────

def conectar_servidor() -> socket.socket:
    """
    Crea un socket TCP/IP y establece la conexión con el servidor.

    Returns:
        socket.socket: Socket conectado y listo para enviar/recibir datos.

    Raises:
        ConnectionRefusedError: Si el servidor no está disponible en HOST:PORT.
        OSError: Para otros errores de red.
    """
    # Configuración del socket TCP/IP (mismo protocolo que el servidor)
    # AF_INET     → protocolo IPv4
    # SOCK_STREAM → comunicación orientada a conexión (TCP)
    cliente_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # Establece la conexión con el servidor
    cliente_socket.connect((HOST, PORT))
    print(f"[CLIENT] Conectado al servidor {HOST}:{PORT}")
    print("[CLIENT] Escribí tus mensajes. Ingresá 'éxito' para finalizar.\n")

    return cliente_socket


# ─────────────────────────────────────────────
# ENVÍO Y RECEPCIÓN DE MENSAJES
# ─────────────────────────────────────────────

def enviar_mensaje(cliente_socket: socket.socket, mensaje: str):
    """
    Codifica el mensaje en UTF-8 y lo envía al servidor.

    Args:
        cliente_socket (socket.socket): Socket conectado al servidor.
        mensaje        (str): Texto a enviar.
    """
    # Codifica el texto como bytes antes de transmitirlo por el socket
    cliente_socket.sendall(mensaje.encode("utf-8"))


def recibir_respuesta(cliente_socket: socket.socket) -> str:
    """
    Espera y recibe la respuesta del servidor.

    Args:
        cliente_socket (socket.socket): Socket conectado al servidor.

    Returns:
        str: Respuesta decodificada enviada por el servidor.
    """
    # Bloquea hasta recibir hasta 1 024 bytes de respuesta
    datos = cliente_socket.recv(1024)
    return datos.decode("utf-8")


# ─────────────────────────────────────────────
# BUCLE PRINCIPAL DE MENSAJERÍA
# ─────────────────────────────────────────────

def iniciar_chat(cliente_socket: socket.socket):
    """
    Bucle interactivo que solicita mensajes al usuario, los envía al
    servidor y muestra la confirmación recibida.
    El bucle termina cuando el usuario escribe 'éxito' o 'exito'.

    Args:
        cliente_socket (socket.socket): Socket conectado al servidor.
    """
    while True:
        try:
            # Lee el mensaje que el usuario quiere enviar
            mensaje = input("Vos → ").strip()

            # Ignorar entradas vacías sin interrumpir el bucle
            if not mensaje:
                print("[CLIENT] El mensaje no puede estar vacío. Intentá de nuevo.")
                continue

            # Verificar si el usuario quiere terminar la sesión
            if mensaje.lower() in PALABRA_SALIDA:
                print("[CLIENT] Sesión finalizada. ¡Hasta luego!")
                break

            # Envía el mensaje al servidor
            enviar_mensaje(cliente_socket, mensaje)

            # Espera y muestra la confirmación del servidor
            respuesta = recibir_respuesta(cliente_socket)
            print(f"Servidor → {respuesta}\n")

        except (BrokenPipeError, ConnectionResetError):
            # El servidor cerró la conexión de forma inesperada
            print("[CLIENT] La conexión con el servidor se perdió.")
            break

        except EOFError:
            # Ocurre si la entrada estándar se cierra (p. ej. en scripts)
            print("\n[CLIENT] Entrada cerrada. Saliendo...")
            break


# ─────────────────────────────────────────────
# PUNTO DE ENTRADA
# ─────────────────────────────────────────────

if __name__ == "__main__":
    try:
        # 1. Conectarse al servidor
        cliente_socket = conectar_servidor()

    except ConnectionRefusedError:
        print(f"[CLIENT] Error: No se pudo conectar a {HOST}:{PORT}.")
        print("[CLIENT] Verificá que server.py esté corriendo antes de iniciar el cliente.")
        exit(1)

    except OSError as e:
        print(f"[CLIENT] Error de red: {e}")
        exit(1)

    # 2. Iniciar el chat interactivo
    try:
        iniciar_chat(cliente_socket)
    finally:
        # Cierra el socket al terminar, en cualquier caso
        cliente_socket.close()
        print("[CLIENT] Socket cerrado.")
