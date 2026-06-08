# Módulo LOAD_CLOUD - Envío asíncrono de datos a AWS
#
# Responsabilidades:
# - Recibir registros válidos.
# - Empaquetarlos en formato JSON.
# - Enviarlos por HTTPS a la URL de AWS Lambda.
# - Incluir el token de seguridad corporativo en la cabecera.

import aiohttp
import asyncio

# Semáforo: limita a 20 conexiones simultáneas máximo
_semaforo = asyncio.Semaphore(20)

async def enviar_a_aws(session: aiohttp.ClientSession, url: str, token: str, cliente_dict: dict) -> bool:
    """
    Envía un registro válido a AWS Lambda de forma asíncrona.
    Retorna True si AWS responde OK (200), o False si falla.
    Usa semáforo para limitar concurrencia y no saturar RDS.
    """
    headers = {
        "Content-Type": "application/json",
        "x-api-token": token  # Nuestro candado de ciberseguridad
    }
    
    async with _semaforo:  # Máximo 20 envíos simultáneos
        try:
            async with session.post(
                url,
                json=cliente_dict,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 200:
                    return True
                elif response.status == 401:
                    print(f"  [!] Error de Seguridad (401): Token inválido para ID {cliente_dict['idcliente']}")
                    return False
                else:
                    body = await response.text()
                    print(f"  [x] Error en la Nube ({response.status}) para ID {cliente_dict['idcliente']}: {body}")
                    return False
                    
        except asyncio.TimeoutError:
            print(f"  [x] Error: AWS tardó demasiado en responder para ID {cliente_dict['idcliente']}.")
            return False
        except Exception as e:
            print(f"  [x] Error crítico de conexión enviando ID {cliente_dict['idcliente']}: {str(e)}")
            return False