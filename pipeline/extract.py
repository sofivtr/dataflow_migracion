# Módulo EXTRACT - Lectura de datos desde origen.db
#
# Responsabilidades:
# - Conectar a la base de datos de origen
# - Leer tabla CLIENTES
# - Retornar filas para procesamiento

import sqlite3
import sys
from typing import List, Tuple
from utils.fecha_utils import normalizar_fecha


QUERY_CLIENTES_DEDUP = """
WITH clientes_enriquecidos AS (
    SELECT
        IDCLIENTE,
        RUT,
        NOMBRE,
        APELLIDOPATERNO,
        APELLIDOMATERNO,
        TELEFONO,
        EMAIL,
        DIRECCION,
        CIUDAD,
        CODIGOPOSTAL,
        FECHAREGISTRO,
        CASE
            WHEN RUT IS NULL OR TRIM(RUT) = '' THEN CAST(IDCLIENTE AS TEXT)
            ELSE UPPER(REPLACE(REPLACE(TRIM(RUT), '.', ''), '-', ''))
        END AS RUT_KEY,
        NORMALIZAR_FECHA(FECHAREGISTRO) AS FECHA_NORM
    FROM CLIENTES
),
clientes_rankeados AS (
    SELECT
        IDCLIENTE,
        RUT,
        NOMBRE,
        APELLIDOPATERNO,
        APELLIDOMATERNO,
        TELEFONO,
        EMAIL,
        DIRECCION,
        CIUDAD,
        CODIGOPOSTAL,
        FECHAREGISTRO,
        ROW_NUMBER() OVER (
            PARTITION BY RUT_KEY
            ORDER BY
                CASE WHEN FECHA_NORM = 'NO DISPONIBLE' THEN 1 ELSE 0 END,
                FECHA_NORM DESC,
                IDCLIENTE DESC
        ) AS RN
    FROM clientes_enriquecidos
)
SELECT
    IDCLIENTE,
    RUT,
    NOMBRE,
    APELLIDOPATERNO,
    APELLIDOMATERNO,
    TELEFONO,
    EMAIL,
    DIRECCION,
    CIUDAD,
    CODIGOPOSTAL,
    FECHAREGISTRO
FROM clientes_rankeados
WHERE RN = 1
ORDER BY IDCLIENTE;
"""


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
    # Extrae registros de CLIENTES dejando solo el más reciente por RUT.
    # Args: conn: Conexión a origen.db.
    # Returns: Lista de tuplas (id_cli, rut, nom, ape_p, ape_m, tel, mail, dir, ciu, cp, fecha).
    # Raises: sqlite3.OperationalError si CLIENTES no existe.
    cursor = conn.cursor()
    
    try:
        conn.create_function("NORMALIZAR_FECHA", 1, normalizar_fecha)
        cursor.execute(QUERY_CLIENTES_DEDUP)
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


def contar_duplicados_filtrados(conn: sqlite3.Connection) -> int:
    # Retorna cuántos registros fueron excluidos por duplicidad de RUT en la extracción.
    cursor = conn.cursor()
    try:
        conn.create_function("NORMALIZAR_FECHA", 1, normalizar_fecha)
        cursor.execute(f"""
            WITH clientes_enriquecidos AS (
                SELECT
                    IDCLIENTE,
                    CASE
                        WHEN RUT IS NULL OR TRIM(RUT) = '' THEN CAST(IDCLIENTE AS TEXT)
                        ELSE UPPER(REPLACE(REPLACE(TRIM(RUT), '.', ''), '-', ''))
                    END AS RUT_KEY,
                    NORMALIZAR_FECHA(FECHAREGISTRO) AS FECHA_NORM
                FROM CLIENTES
            ),
            clientes_rankeados AS (
                SELECT
                    IDCLIENTE,
                    ROW_NUMBER() OVER (
                        PARTITION BY RUT_KEY
                        ORDER BY
                            CASE WHEN FECHA_NORM = 'NO DISPONIBLE' THEN 1 ELSE 0 END,
                            FECHA_NORM DESC,
                            IDCLIENTE DESC
                    ) AS RN
                FROM clientes_enriquecidos
            )
            SELECT COUNT(*)
            FROM clientes_rankeados
            WHERE RN > 1
        """)
        return cursor.fetchone()[0]
    finally:
        cursor.close()
