# Módulo LOAD - Carga de datos procesados a destino.db
#
# Responsabilidades:
# - Conectar a base de datos de destino
# - Insertar registros procesados
# - Manejar errores de inserción
# - Confirmar transacciones

import sqlite3
from typing import Tuple


def conectar_destino(db_path: str = 'db/destino.db') -> sqlite3.Connection:
    # Establece conexión con la base de datos de destino.
    # Args: db_path: Ruta a destino.db.
    # Returns: Conexión SQLite.
    # Raises: sqlite3.OperationalError si hay error de conexión.
    try:
        conn = sqlite3.connect(db_path)
        return conn
    except sqlite3.OperationalError as e:
        print(f"Error al conectar a {db_path}: {e}")
        raise
    except Exception as e:
        print(f"Error inesperado: {e}")
        raise


def insertar_cliente(conn: sqlite3.Connection, cliente_procesado: Tuple) -> bool:
    # Inserta un cliente procesado en la tabla CLIENTES_LIMPIOS.
    # Args: conn: Conexión a destino.db; cliente_procesado: tupla procesada.
    # Returns: True si se insertó exitosamente, False si hubo error.
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO CLIENTES_LIMPIOS 
            (IDCLIENTE, RUT, NOMBRE, APELLIDOPATERNO, APELLIDOMATERNO, 
             TELEFONO, EMAIL, DIRECCION, CIUDAD, CODIGOPOSTAL, FECHAREGISTRO,
             ESTADO_REGISTRO, MOTIVO_RECHAZO)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, cliente_procesado)
        return True
    except sqlite3.IntegrityError as e:
        # Error de constraints (ej: RUT duplicado, IDCLIENTE duplicado)
        print(f"IntegrityError al insertar ID {cliente_procesado[0]}: {e}")
        return False
    except Exception as e:
        print(f"Error al insertar ID {cliente_procesado[0]}: {e}")
        return False
    finally:
        cursor.close()


def confirmar_cambios(conn: sqlite3.Connection) -> bool:
    # Confirma todas las inserciones (COMMIT).
    # Returns: True si fue exitoso.
    try:
        conn.commit()
        return True
    except Exception as e:
        print(f"Error al confirmar cambios: {e}")
        return False


def contar_registros_destino(conn: sqlite3.Connection) -> int:
    # Retorna cantidad total de registros en CLIENTES_LIMPIOS.
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM CLIENTES_LIMPIOS")
        count = cursor.fetchone()[0]
        return count
    finally:
        cursor.close()
