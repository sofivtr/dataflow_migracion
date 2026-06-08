import json
import os
import psycopg2

# Variable global para reutilizar la conexión a la base de datos
# Esto permite que Lambda no tenga que abrir una nueva conexión en cada invocación
_conn = None

def get_conn():
    """
    Función para obtener la conexión a RDS PostgreSQL.
    Requiere las variables de entorno: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS
    """
    global _conn
    # Si no existe conexión o la conexión anterior está cerrada, se crea una nueva
    if _conn is None or _conn.closed:
        _conn = psycopg2.connect(
            host=os.environ['DB_HOST'],
            port=int(os.environ['DB_PORT']),
            dbname=os.environ['DB_NAME'],
            user=os.environ['DB_USER'],
            password=os.environ['DB_PASS'],
            connect_timeout=5,
            sslmode='require'
        )
    # Retornar la conexión activa para ser reutilizada        
    return _conn
    

def crear_tabla(conn):
    """
    Función para crear la tabla clientes_limpios si aún no existe en RDS.
    Esta tabla almacena los registros válidos enviados desde el pipeline local.
    """

    # Crear cursor para ejecutar sentencias SQL en PostgreSQL
    with conn.cursor() as cur:

        # Query de creación de tabla
        # Se usa IF NOT EXISTS para evitar error si la tabla ya fue creada antes
        cur.execute("""
            CREATE TABLE IF NOT EXISTS clientes_limpios (
                idcliente        INTEGER PRIMARY KEY,
                rut              TEXT NOT NULL,
                nombre           TEXT,
                apellido_paterno TEXT,
                apellido_materno TEXT,
                fecha_registro   TEXT,
                telefono_cifrado TEXT,
                email_cifrado    TEXT,
                direccion        TEXT,
                ciudad           TEXT,
                codigo_postal    TEXT,
                estado_registro  TEXT,
                detalle          TEXT,
                fecha_carga      TIMESTAMP DEFAULT NOW()
            )
        """)

        # Confirmar la creación de la tabla en la base de datos
        conn.commit()

def lambda_handler(event, context):
    """
    Función Lambda para recibir registros desde el pipeline local e insertarlos en RDS.
    Requiere token de seguridad mediante el header x-api-token.
    """

    # 1. Validar token
    # Obtener el token esperado desde las variables de entorno de AWS Lambda
    token_esperado = os.environ.get('API_TOKEN', '')

    # Obtener los headers enviados en la solicitud HTTP
    headers = event.get('headers') or {}

    # Leer el token recibido desde el header x-api-token
    token_recibido = headers.get('x-api-token', '')

    # Comparar el token recibido con el token esperado
    # Si no coinciden, se rechaza la solicitud con estado 401
    if token_recibido != token_esperado:
        print(f"ERROR Token invalido recibido")
        return {
            'statusCode': 401,
            'body': json.dumps({'error': 'Token invalido'})
        }

    # 2. Parsear body
    # Parsear el cuerpo del evento, que contiene el registro enviado desde el script local
    try:
        body = json.loads(event.get('body') or '{}')
    except Exception:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'JSON invalido'})
        }

    # 3. Validar campos minimos
    # Se validan los campos obligatorios antes de intentar insertar en la base de datos
    for campo in ['idcliente', 'rut', 'nombre']:
        if campo not in body:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': f'Campo faltante: {campo}'})
            }

    # Obtener el identificador principal del cliente recibido
    idcliente = body['idcliente']

    # Logs informativos para CloudWatch
    print(f"INFO Token validado")
    print(f"INFO Registro recibido idcliente={idcliente}")

    # 4. Insertar en RDS
    try:
        # Obtener conexión activa a RDS PostgreSQL
        conn = get_conn()

        # Crear la tabla destino si todavía no existe
        crear_tabla(conn)

        # Crear cursor para ejecutar la inserción SQL
        with conn.cursor() as cur:

            # Query de inserción del registro limpio en PostgreSQL
            # ON CONFLICT evita duplicar registros si el idcliente ya existe
            cur.execute("""
                INSERT INTO clientes_limpios
                (idcliente, rut, nombre, apellido_paterno, apellido_materno,
                 fecha_registro, telefono_cifrado, email_cifrado,
                 direccion, ciudad, codigo_postal, estado_registro, detalle)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (idcliente) DO NOTHING
            """, (
                idcliente,
                body.get('rut'),
                body.get('nombre'),
                body.get('apellido_paterno'),
                body.get('apellido_materno'),
                body.get('fecha_registro'),
                body.get('telefono_cifrado'),
                body.get('email_cifrado'),
                body.get('direccion'),
                body.get('ciudad'),
                body.get('codigo_postal'),
                body.get('estado_registro', 'Valido'),
                body.get('detalle', '')
            ))

            # Confirmar la inserción en la base de datos
            conn.commit()

        # Log de inserción correcta para evidencia en CloudWatch
        print(f"INFO Registro insertado en RDS idcliente={idcliente}")

        # Respuesta correcta hacia el cliente que invocó la Lambda
        return {
            'statusCode': 200,
            'body': json.dumps({'ok': True, 'idcliente': idcliente})
        }

    except Exception as e:
        # Log de error para CloudWatch en caso de falla al insertar en RDS
        print(f"ERROR insertando idcliente={idcliente}: {e}")

        # Si ocurre un error, se revierte la transacción pendiente
        if _conn:
            try: _conn.rollback()
            except: pass

        # Respuesta de error interno del servidor
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }