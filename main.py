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
from pipeline.extract import conectar_origen, extraer_clientes, contar_registros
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
        "totales": 0,
        "procesados_ok": 0,
        "rut_formateados": 0,
        "rechazados_rut_invalidos": 0,
        "rechazados_rut_vacios": 0,
        "rechazados_fechas_invalidas": 0,
        "errores_insercion": 0,
        "fechas_corregidas": 0
    }
    
    rechazados_log = []
    
    print("--- Iniciando Pipeline de Migración (ETL) ---\n")
    
    # EXTRACT: Leer datos de origen
    try:
        filas = extraer_clientes(conn_origen)
        print(f"Extraídos {len(filas)} registros desde CLIENTES\n")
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
        
        # Contar si fecha fue corregida
        fecha_original = fila[10]
        fecha_procesada = cliente_procesado[10]
        if fecha_original != fecha_procesada:
            stats["fechas_corregidas"] += 1
        
        # Contar RUTs formateados cuando el RUT era válido y se corrigió su formato
        if cliente_procesado[1] != fila[1] and cliente_procesado[11] == 'Válido':
            stats["rut_formateados"] += 1
        
        # Contar rechazos por motivo
        estado_registro = cliente_procesado[11]
        motivo_rechazo = cliente_procesado[12]
        if estado_registro == 'Rechazado':
            if motivo_rechazo and "Campo RUT vacío" in motivo_rechazo:
                stats["rechazados_rut_vacios"] += 1
            if motivo_rechazo and "RUT inválido" in motivo_rechazo:
                stats["rechazados_rut_invalidos"] += 1
            if motivo_rechazo and "Fecha inválida" in motivo_rechazo:
                stats["rechazados_fechas_invalidas"] += 1
        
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
    
    # Generar reporte
    print("\n" + "="*60)
    print("ESTADÍSTICAS DE MIGRACIÓN - REPORTE OFICIAL")
    print("="*60)
    print(f"Registros Totales:                 {stats['totales']}")
    print(f"Insertados en destino:             {stats['procesados_ok']}")
    print(f"RUT formateados:                   {stats['rut_formateados']}")
    print(f"Fechas Normalizadas:               {stats['fechas_corregidas']}")
    print(f"Rechazados (RUT inválido):         {stats['rechazados_rut_invalidos']}")
    print(f"Rechazados (RUT vacío):            {stats['rechazados_rut_vacios']}")
    print(f"Rechazados (Fecha inválida):       {stats['rechazados_fechas_invalidas']}")
    print(f"Errores en Inserción:              {stats['errores_insercion']}")
    print("="*60)
    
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


if __name__ == "__main__":
    stats = ejecutar()
    sys.exit(0 if stats["procesados_ok"] > 0 else 1)
