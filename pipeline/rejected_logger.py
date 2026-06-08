# Módulo REJECTED_LOGGER - Guardado asíncrono de descartados
#
# Responsabilidades:
# - Recibir los registros que no pasaron la validación.
# - Escribirlos en un archivo de texto plano (logs/descartados.log).
# - Hacerlo de forma asíncrona para no bloquear el envío a la nube.

import asyncio
import os
import json
from datetime import datetime

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "descartados.log")

def _escribir_log(linea: str):
    """Función tradicional (síncrona) que escribe físicamente en el disco."""
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)
        
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(linea + "\n")

async def log_descartado(cliente_procesado: tuple):
    """
    Función asíncrona que empaqueta el error y lo manda a escribir en un hilo separado.
    """
    # Transformamos la tupla en un diccionario para que sea fácil de leer en el log
    registro_log = {
        "timestamp": datetime.utcnow().isoformat(),
        "idcliente": cliente_procesado[0],
        "rut_ingresado": cliente_procesado[1],
        "estado": cliente_procesado[11],
        "motivo_rechazo": cliente_procesado[12]
    }
    
    linea_json = json.dumps(registro_log)
    
    # Esto es la magia asíncrona: Delega la escritura a un hilo en segundo plano
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _escribir_log, linea_json)