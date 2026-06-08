# MAIN_ASYNC.PY - Orquestador Principal y Asíncrono (Pipeline ETL)
#
# Ejecuta el flujo ETL completo de manera híbrida:
# 1. Extracción y Transformación -> Síncrono
# 2. Carga en AWS y Guardado de Logs -> Asíncrono (Paralelo)

import os
import sys
import asyncio
import aiohttp
import time
from dotenv import load_dotenv

# Importar funciones de extracción y transformación de la Parcial 2 >:3
from pipeline.extract import conectar_origen, extraer_clientes, contar_registros, contar_duplicados_filtrados
from pipeline.transform import procesar_cliente

# Importar los nuevos módulos asíncronos que creamos recién
# (Asegúrate de que el nombre del archivo coincida. Si le pusiste load_cloud_async.py, cámbialo abajo)
from pipeline.load_cloud import enviar_a_aws 
from pipeline.rejected_logger import log_descartado

# Cargar variables de entorno (El .env con las claves)
load_dotenv()
LAMBDA_URL = os.getenv("LAMBDA_URL")
API_TOKEN = os.getenv("API_TOKEN")

async def procesar_flujo():
    # Validar seguridad antes de partir
    if not LAMBDA_URL or not API_TOKEN:
        print("Error: Faltan credenciales (LAMBDA_URL o API_TOKEN) en el archivo .env")
        sys.exit(1)

    print("--- Iniciando Pipeline de Migración (ETL) ASÍNCRONO ---")
    tiempo_inicio = time.time()

    # 1. EXTRACT: Conectar y Extraer (Síncrono, reutilizando tu código)
    try:
        conn_origen = conectar_origen('db/origen.db')
        total_origen = contar_registros(conn_origen)
        duplicados = contar_duplicados_filtrados(conn_origen)
        filas = extraer_clientes(conn_origen)
        conn_origen.close()
        print(f"Extraídos {len(filas)} registros únicos desde CLIENTES.\n")
    except Exception as e:
        print(f"Error en extracción: {e}")
        sys.exit(1)

    # Estadísticas para el reporte final
    stats = {
        "evaluados": 0, "enviados_ok": 0, "errores_envio": 0,
        "transformados": 0, "sin_cambios": 0, "descartados": 0,
        "rut_invalido": 0, "rut_vacio": 0
    }

    tareas = [] # Aquí guardaremos los envíos paralelos

    print("--- Transformando y Despachando a la Nube ---")
    
    # 2. TRANSFORM Y LOAD ASÍNCRONO
    # Abrimos una sesión HTTP única para disparar múltiples conexiones rápidas
    async with aiohttp.ClientSession() as session:
        for fila in filas:
            stats["evaluados"] += 1
            
            # TRANSFORMACIÓN SÍNCRONA
            cliente_procesado = procesar_cliente(fila)
            estado_registro = cliente_procesado[11]
            detalle = cliente_procesado[12]

            # Clasificar métricas y crear tareas
            if estado_registro == 'Descartado':
                stats["descartados"] += 1
                if detalle == "RUT inválido": stats["rut_invalido"] += 1
                elif detalle == "RUT vacío": stats["rut_vacio"] += 1
                
                # DISPARAR TAREA A DISCO (Registro rechazado -> archivo local)
                tarea = asyncio.create_task(log_descartado(cliente_procesado))
                tareas.append(tarea)
                
            else:
                if estado_registro == 'Transformado': stats["transformados"] += 1
                elif estado_registro == 'Sin cambios': stats["sin_cambios"] += 1
                
                # Convertimos la tupla en diccionario para mandarla en JSON a AWS
                cliente_dict = {
                    "idcliente": cliente_procesado[0],
                    "rut": cliente_procesado[1],
                    "nombre": cliente_procesado[2],
                    "apellido_paterno": cliente_procesado[3],
                    "apellido_materno": cliente_procesado[4],
                    "telefono_cifrado": cliente_procesado[5],
                    "email_cifrado": cliente_procesado[6],
                    "direccion": cliente_procesado[7],
                    "ciudad": cliente_procesado[8],
                    "codigo_postal": cliente_procesado[9],
                    "fecha_registro": cliente_procesado[10]
                }
                
                # DISPARAR TAREA A AWS (Registro válido -> a la nube)
                tarea = asyncio.create_task(enviar_a_aws(session, LAMBDA_URL, API_TOKEN, cliente_dict))
                tareas.append(tarea)

        # 3. EJECUCIÓN PARALELA: Esperar a que todos los envíos terminen a la vez
        print(f"\n[SINCRÓNICO]  Extract + Transform completado: {stats['evaluados']} registros procesados")
        print(f"[ASÍNCRONO]   Lanzando {len(tareas)} tareas en paralelo hacia AWS y log...")
        resultados = await asyncio.gather(*tareas)
        print(f"[ASÍNCRONO]   Todas las tareas finalizaron correctamente\n")
        
        # Contar cuántos envíos a AWS fueron exitosos (retornaron True)
        for res in resultados:
            if res is True:
                stats["enviados_ok"] += 1
            elif res is False:
                stats["errores_envio"] += 1

    tiempo_fin = time.time()
    
    # 4. REPORTE OFICIAL (Para el profesor)
    print("\n" + "="*72)
    print("ESTADISTICAS DE MIGRACION - REPORTE OFICIAL (ASINCRONO)")
    print("="*72)
    print(f" Tiempo de ejecución................: {round(tiempo_fin - tiempo_inicio, 2)} segundos")
    print(f" Registros en origen................: {total_origen}")
    print(f" Duplicados filtrados (extract).....: {duplicados}")
    print(f" Registros evaluados................: {stats['evaluados']}")
    print(f" Registros descartados (logs local).: {stats['descartados']}")
    print(f" Registros enviados a AWS...........: {stats['transformados'] + stats['sin_cambios']}")
    print(f"   - Exitosos (HTTP 200)............: {stats['enviados_ok']}")
    print(f"   - Fallidos (HTTP 4xx/5xx)........: {stats['errores_envio']}")
    print("="*72)

if __name__ == "__main__":
    # Inicia el motor asíncrono
    asyncio.run(procesar_flujo())