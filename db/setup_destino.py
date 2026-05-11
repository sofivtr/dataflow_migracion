import sqlite3
import os
import sys

def inicializar_destino():
    # Crea la base de datos DESTINO con la tabla CLIENTES_LIMPIOS.
    # Características:
    # - RUT: Validado y formateado (XX.XXX.XXX-X) cuando sea posible
    # - Fechas: Normalizadas a ISO 8601 (AAAA-MM-DD)
    # - Email y Teléfono: Cifrados con AES-256 (base64)
    # - Todos los campos excepto IDCLIENTE son TEXT para máxima compatibilidad
    # - Se preservan registros rechazados para análisis posterior
    
    db_name = 'db/destino.db'
    
    # Crear directorio db/ si no existe
    os.makedirs('db', exist_ok=True)
    
    # Eliminar DB antigua si existe
    if os.path.exists(db_name):
        try:
            os.remove(db_name)
            print("Base de datos anterior eliminada.")
        except PermissionError:
            print(f"No se pudo eliminar '{db_name}'. Asegúrate de que no esté abierta.")
            return False

    # Crear conexión
    try:
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
    except Exception as e:
        print(f"Error al crear '{db_name}': {e}")
        return False
    
    ddl_destino = """
    CREATE TABLE CLIENTES_LIMPIOS (
        IDCLIENTE         INTEGER PRIMARY KEY,
        RUT               TEXT,
        NOMBRE            TEXT,
        APELLIDOPATERNO   TEXT,
        APELLIDOMATERNO   TEXT,
        TELEFONO          TEXT,
        EMAIL             TEXT,
        DIRECCION         TEXT,
        CIUDAD            TEXT,
        CODIGOPOSTAL      TEXT,
        FECHAREGISTRO     TEXT,
        ESTADO_REGISTRO   TEXT,
        MOTIVO_RECHAZO    TEXT
    );
    """
    
    try:
        cursor.execute(ddl_destino)
        conn.commit()
        
        # Verificar que se creó correctamente
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='CLIENTES_LIMPIOS'")
        if cursor.fetchone():
            print("Base de datos DESTINO preparada (tabla CLIENTES_LIMPIOS creada).")
            conn.close()
            return True
        else:
            print("Tabla CLIENTES_LIMPIOS no se creó correctamente.")
            conn.close()
            return False
            
    except Exception as e:
        print(f"Error al crear tabla: {e}")
        conn.close()
        return False

if __name__ == "__main__":
    exito = inicializar_destino()
    sys.exit(0 if exito else 1)