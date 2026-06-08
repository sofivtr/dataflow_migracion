# MAIN.PY - Orquestador Principal de Migración (Pipeline ETL)
#
# Ejecuta el flujo ETL completo:
# 1. Setup de bases de datos (origen y destino)
# 2. Extrae datos de origen.db
# 3. Transforma (valida, normaliza, cifra) cada registro
# 4. Carga registros limpios a destino.db
# 5. Genera reporte estadístico
#
# Ejecución:
#     python main.py

import os
import sys
from typing import Dict

sys.dont_write_bytecode = True

# Importar funciones del pipeline
from pipeline.extract import conectar_origen, extraer_clientes, contar_registros, contar_duplicados_filtrados
from pipeline.transform import procesar_cliente
from pipeline.load import conectar_destino, insertar_cliente, confirmar_cambios, contar_registros_destino


def ejecutar_setup() -> bool:
    # Ejecuta automáticamente los scripts de setup antes de migrar.
    # Returns: True si fue exitoso, False si hubo errores.
    print("--- Preparando Bases de Datos ---")
    
    try:
        from db.setup_origen import inicializar_origen
        from db.setup_destino import inicializar_destino
        
        exito_origen = inicializar_origen()
        exito_destino = inicializar_destino()
        
        if exito_origen and exito_destino:
            print("Setup completado exitosamente.\n")
            return True
        else:
            print("Setup completado con errores.\n")
            return False
            
    except ImportError as e:
        print(f"Error al importar setup: {e}")
        return False
    except Exception as e:
        print(f"Error durante setup: {e}")
        return False


def validar_archivos() -> bool:
    # Valida que existan los archivos y carpetas necesarios.
    # Returns: True si todo existe, False si falta algo.
    archivos_requeridos = [
        'db/origen.db',
        'db/destino.db',
    ]
    
    for archivo in archivos_requeridos:
        if not os.path.exists(archivo):
            print(f"Advertencia: {archivo} no existe")
            return False
    
    return True


def ejecutar() -> Dict:
    # FLUJO PRINCIPAL: Ejecuta el pipeline ETL completo.
    # Returns: Dict con estadísticas de la migración.
    
    # Ejecutar setup automáticamente
    if not ejecutar_setup():
        print("Setup falló. Abortando migración.")
        sys.exit(1)
    
    # Validar archivos
    if not validar_archivos():
        print("Archivos requeridos no encontrados. Abortando.")
        sys.exit(1)
    
    # Conectar a bases de datos
    try:
        conn_origen = conectar_origen('db/origen.db')
        conn_destino = conectar_destino('db/destino.db')
    except Exception as e:
        print(f"No se pudieron conectar a las bases de datos: {e}")
        sys.exit(1)
    
    # Estadísticas
    stats = {
        "total_origen": 0,
        "duplicados_filtrados": 0,
        "totales": 0,
        "procesados_ok": 0,
        "validos_totales": 0,
        "descartados": 0,
        "descartados_rut_invalido": 0,
        "descartados_campo_vacio": 0,
        "transformados": 0,
        "sin_cambios": 0,
        "errores_insercion": 0,
    }
    
    rechazados_log = []
    
    print("--- Iniciando Pipeline de Migración (ETL) ---\n")
    
    # EXTRACT: Leer datos de origen
    try:
        stats["total_origen"] = contar_registros(conn_origen)
        stats["duplicados_filtrados"] = contar_duplicados_filtrados(conn_origen)
        filas = extraer_clientes(conn_origen)
        print(f"Extraídos {len(filas)} registros únicos desde CLIENTES")
        print(f"Registros duplicados filtrados en origen: {stats['duplicados_filtrados']}\n")
    except Exception as e:
        print(f"Error en EXTRACT: {e}")
        conn_origen.close()
        conn_destino.close()
        sys.exit(1)
    
    # TRANSFORM + LOAD: Procesar cada registro
    print("--- Procesando Registros ---")
    for idx, fila in enumerate(filas, 1):
        stats["totales"] += 1
        
        # TRANSFORM
        cliente_procesado = procesar_cliente(fila)

        # Contar estados y detalle
        estado_registro = cliente_procesado[11]
        detalle = cliente_procesado[12]

        if estado_registro == 'Descartado':
            stats["descartados"] += 1
            if detalle == "RUT inválido":
                stats["descartados_rut_invalido"] += 1
            elif detalle == "RUT vacío":
                stats["descartados_campo_vacio"] += 1
        elif estado_registro == 'Transformado':
            stats["transformados"] += 1
        elif estado_registro == 'Sin cambios':
            stats["sin_cambios"] += 1
        
        # LOAD
        if insertar_cliente(conn_destino, cliente_procesado):
            stats["procesados_ok"] += 1
            if idx % 50 == 0:
                print(f"  [{idx}/{len(filas)}] registros procesados...")
        else:
            stats["errores_insercion"] += 1
            rechazados_log.append(f"ID {fila[0]}: Error al insertar en destino")
    
    # Confirmar cambios en destino
    confirmar_cambios(conn_destino)

    # Registros válidos: no descartados (transformados + sin cambios)
    stats["validos_totales"] = stats["transformados"] + stats["sin_cambios"]
    
    # Generar reporte estructurado
    print("\n" + "="*72)
    print("ESTADISTICAS DE MIGRACION - REPORTE OFICIAL")
    print("="*72)

    print("\n[1] RESUMEN GENERAL")
    print(f"  Registros en origen..................: {stats['total_origen']}")
    print(f"  Duplicados filtrados (extract).......: {stats['duplicados_filtrados']}")
    print(f"  Registros evaluados..................: {stats['totales']}")
    print(f"  Registros cargados en destino........: {stats['procesados_ok']}")
    print(f"  Errores en insercion.................: {stats['errores_insercion']}")

    print("\n[2] CALIDAD DE DATOS (ESTADO_REGISTRO)")
    print(f"  Registros validos totales............: {stats['validos_totales']}")
    print(f"    - Transformados....................: {stats['transformados']}")
    print(f"    - Sin cambios......................: {stats['sin_cambios']}")
    print(f"  Registros descartados................: {stats['descartados']}")
    print(f"    - Detalle 'RUT invalido'...........: {stats['descartados_rut_invalido']}")
    print(f"    - Detalle 'RUT vacio'.............: {stats['descartados_campo_vacio']}")

    print("="*72)
    
    # Mostrar detalle de rechazados
    if rechazados_log:
        print("\nRegistros rechazados (primeros 10):")
        for log_entry in rechazados_log[:10]:
            print(f"   {log_entry}")
        if len(rechazados_log) > 10:
            print(f"   ... y {len(rechazados_log) - 10} más")
    
    # Verificar integridad destino
    try:
        total_destino = contar_registros_destino(conn_destino)
        print(f"\nMigración completada. Total en destino: {total_destino} registros limpios.")
    except Exception as e:
        print(f"\nNo se pudo contar registros en destino: {e}")
    
    conn_origen.close()
    conn_destino.close()
    
    return stats

def cliente_to_dict(cliente):

    return {
        "idcliente": cliente[0],
        "rut": cliente[1],
        "nombre": cliente[2],
        "apellido_paterno": cliente[3],
        "apellido_materno": cliente[4],
        "telefono_cifrado": cliente[5],
        "email_cifrado": cliente[6],
        "direccion": cliente[7],
        "ciudad": cliente[8],
        "codigo_postal": cliente[9],
        "fecha_registro": cliente[10],
        "estado_registro": cliente[11],
        "detalle": cliente[12]
    }


if __name__ == "__main__":
    stats = ejecutar()
    sys.exit(0 if stats["procesados_ok"] > 0 else 1)
