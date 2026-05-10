# Módulo EXTRACT - Lectura de datos desde origen.db
#
# Responsabilidades:
# - Conectar a la base de datos de origen
# - Leer tabla CLIENTES
# - Retornar filas para procesamiento

import sqlite3
import sys
from typing import List, Tuple


def conectar_origen(db_path: str = 'db/origen.db') -> sqlite3.Connection:
    # Establece conexión con la base de datos de origen.
    # Args: db_path: Ruta a origen.db.
    # Returns: Conexión SQLite.
    # Raises: FileNotFoundError si origen.db no existe, sqlite3.OperationalError si hay error de conexión.
    try:
        conn = sqlite3.connect(db_path)
        return conn
    except sqlite3.OperationalError as e:
        print(f"Error al conectar a {db_path}: {e}")
        raise
    except Exception as e:
        print(f"Error inesperado: {e}")
        raise


def extraer_clientes(conn: sqlite3.Connection) -> List[Tuple]:
    # Extrae todos los registros de la tabla CLIENTES.
    # Args: conn: Conexión a origen.db.
    # Returns: Lista de tuplas (id_cli, rut, nom, ape_p, ape_m, tel, mail, dir, ciu, cp, fecha).
    # Raises: sqlite3.OperationalError si CLIENTES no existe.
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM CLIENTES")
        filas = cursor.fetchall()
        return filas
    except sqlite3.OperationalError as e:
        print(f"Error al leer CLIENTES: {e}")
        raise
    finally:
        cursor.close()


def contar_registros(conn: sqlite3.Connection) -> int:
    # Retorna cantidad total de registros en CLIENTES.
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM CLIENTES")
        count = cursor.fetchone()[0]
        return count
    finally:
        cursor.close()
