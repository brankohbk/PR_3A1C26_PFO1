# Chat Cliente-Servidor con SQLite

Un sistema de chat basado en sockets TCP/IP que implementa comunicación bidireccional entre cliente y servidor, con persistencia de mensajes en SQLite.

## 📋 Características

- ✅ **Servidor TCP/IP** en `localhost:5000`
- ✅ **Soporte multihilo** para múltiples clientes simultáneos
- ✅ **Base de datos SQLite** para almacenar mensajes
- ✅ **Grabación de timestamps** ISO-8601 de cada mensaje
- ✅ **Cierre seguro** con Ctrl+C
- ✅ **Prevención de puertos duplicados** (SO_EXCLUSIVEADDRUSE en Windows)
- ✅ **Manejo de errores** robusto
- ✅ **Funciones de lectura** para recuperar todos los mensajes

---

## 🗂️ Estructura del Proyecto

```
.
├── server.py          # Servidor TCP/IP principal
├── client.py          # Cliente para conectarse al servidor
├── database.py        # Módulo de acceso a datos SQLite
├── test_db.py         # Tests para la base de datos
├── .gitignore         # Configuración de git
└── README.md          # Este archivo
```

---

## 🛠️ Requisitos

- **Python 3.7+**
- Módulos estándar: `socket`, `sqlite3`, `threading`, `signal`

No requiere dependencias externas.

---

## 🚀 Uso Rápido

### 1. Iniciar el servidor

```bash
python server.py
```

**Salida esperada:**
```
[DB] Base de datos lista en 'mensajes.db'.
[SERVER] Escuchando en localhost:5000 ...
[SERVER] Esperando clientes... (Ctrl+C para detener)
```

### 2. Conectar un cliente (en otra terminal)

```bash
python client.py
```

**Salida esperada:**
```
[CLIENT] Conectado al servidor localhost:5000
[CLIENT] Escribí tus mensajes. Ingresá 'éxito' para finalizar.

> Hola servidor
[CLIENT] Respuesta: Mensaje recibido: 2026-04-18T15:30:45

> Otro mensaje
[CLIENT] Respuesta: Mensaje recibido: 2026-04-18T15:30:52

> éxito
[CLIENT] Desconectado.
```

### 3. Detener el servidor

Presiona **Ctrl+C** en la terminal del servidor:
```
^C
[SERVER] ⚠️  Ctrl+C presionado. Apagando servidor...
[SERVER] Socket cerrado. Saliendo del bucle de aceptación.
[SERVER] Hasta luego.
```

---

## 📁 Descripción de Archivos

### `server.py`
Servidor TCP/IP que:
- Escucha en `localhost:5000`
- Acepta múltiples clientes concurrentes (un hilo por cliente)
- Guarda mensajes en SQLite
- Responde con timestamps
- Cierra correctamente con Ctrl+C

**Funciones principales:**
- `inicializar_socket()` – Configura el socket del servidor
- `manejar_cliente()` – Gestiona la comunicación con cada cliente
- `aceptar_conexiones()` – Bucle principal de aceptación
- `registrar_handler_cierre()` – Manejo de Ctrl+C

### `client.py`
Cliente TCP/IP que:
- Se conecta al servidor
- Envía múltiples mensajes
- Recibe confirmaciones con timestamp
- Cierra la conexión escribiendo "éxito"

**Funciones principales:**
- `conectar_servidor()` – Establece conexión TCP
- `enviar_mensajes()` – Bucle de lectura y envío de mensajes

### `database.py`
Módulo de acceso a datos que:
- Crea la tabla `mensajes` automáticamente
- Guarda mensajes con timestamp
- Recupera todos los mensajes almacenados

**Funciones principales:**
- `inicializar_db()` – Crea BD y tabla
- `guardar_mensaje(contenido, ip_cliente)` – Inserta mensaje
- `obtener_mensajes()` – Recupera todos los mensajes

**Tabla `mensajes`:**
```sql
CREATE TABLE mensajes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    contenido   TEXT    NOT NULL,
    fecha_envio TEXT    NOT NULL,  -- ISO-8601
    ip_cliente  TEXT    NOT NULL
)
```

### `test_db.py`
Tests unitarios para la funcionalidad de base de datos.

---

## 🔧 Configuración

### Cambiar el puerto

En `server.py` y `client.py`, modifica la constante `PORT`:

```python
PORT = 5000  # Cambiar este valor
```

### Cambiar la ruta de la base de datos

En `database.py`, modifica `DB_PATH`:

```python
DB_PATH = "mensajes.db"  # Cambiar esta ruta
```

---

## ⚡ Características Técnicas

### Prevención de Puertos Duplicados
- **Windows**: Usa `SO_EXCLUSIVEADDRUSE` para reservar el puerto exclusivamente
- **Unix/Linux**: Usa `SO_REUSEADDR` para permitir reinicio rápido
- Si se intenta correr 2 servidores, el segundo rechaza el puerto

### Timeout de Socket
- `socket.settimeout(1.0)` → El socket se desbloquea cada segundo
- Permite revisar la bandera `debe_cerrar` sin esperar una conexión

### Manejo de Signals
- Registra handler para SIGINT (Ctrl+C)
- Establece la bandera `debe_cerrar` en True
- El bucle principal detecta la bandera y sale limpiamente

### Hilos Daemon
- Cada cliente se maneja en un hilo `daemon=True`
- Los hilos se cierran automáticamente al salir del proceso principal

---

## 📊 Ejemplo de Uso Completo

### Terminal 1 (Servidor)
```bash
$ python server.py
[DB] Base de datos lista en 'mensajes.db'.
[SERVER] Escuchando en localhost:5000 ...
[SERVER] Esperando clientes... (Ctrl+C para detener)
[SERVER] Cliente conectado desde 127.0.0.1:54321
[DB] Mensaje guardado (id=1) de 127.0.0.1 a las 2026-04-18T15:30:45.
[SERVER] Mensaje recibido de 127.0.0.1: 'Hola'
[DB] Mensaje guardado (id=2) de 127.0.0.1 a las 2026-04-18T15:30:50.
[SERVER] Mensaje recibido de 127.0.0.1: 'Otro mensaje'
[SERVER] Cliente 127.0.0.1 desconectado.
```

### Terminal 2 (Cliente)
```bash
$ python client.py
[CLIENT] Conectado al servidor localhost:5000
[CLIENT] Escribí tus mensajes. Ingresá 'éxito' para finalizar.

> Hola
[CLIENT] Respuesta: Mensaje recibido: 2026-04-18T15:30:45

> Otro mensaje
[CLIENT] Respuesta: Mensaje recibido: 2026-04-18T15:30:50

> éxito
[CLIENT] Desconectado.
```

---

## 🔍 Recuperar Mensajes

Para acceder a los mensajes guardados:

```python
from database import obtener_mensajes

mensajes = obtener_mensajes()
for id, contenido, fecha, ip in mensajes:
    print(f"[{id}] {fecha} - {ip}: {contenido}")
```

---

## ❌ Solución de Problemas

### Error: "El puerto 5000 ya está en uso"
```
[SERVER] El puerto 5000 ya está en uso. 
Cerrá el proceso que lo ocupa o cambiá PORT en la configuración.
```
**Solución:** Cambiar `PORT` en la configuración o matar el proceso que usa el puerto.

### Error: "ConnectionRefusedError"
```
ConnectionRefusedError: [WinError 10061] No se pudo establecer conexión. 
El servidor rechazó activamente la conexión
```
**Solución:** Asegurate de que el servidor está corriendo antes de iniciar el cliente.

### Ctrl+C no funciona
**En Windows:** El timeout de socket (1 segundo) permite que Ctrl+C funcione correctamente.

---

## 📝 Notas de Desarrollo

- Los mensajes se guardan con **timestamps ISO-8601**
- La **IP del cliente** se registra automáticamente
- Los **hilos son daemon**, se cierran al salir del servidor
- Se usa **parametrized queries** para evitar SQL injection
- El código sigue **PEP 8** de estilo Python

---

## 👨‍💻 Autor

Branko Haberkon

---

## 📖 Bibliografía

- Apuntes de la plataforma (Moodle IFTS)
- Claude.ai (Anthropic)
- Copilot (VS Code, Microsoft)

---

## 📄 Licencia

Libre para uso educativo y personal.
