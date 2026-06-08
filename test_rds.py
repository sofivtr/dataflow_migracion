import psycopg2

conn = psycopg2.connect(
    host="dataflow-db.c9jsixarvuts.us-east-1.rds.amazonaws.com",
    port=5432,
    dbname="dataflow",
    user="postgres",
    password="DataFlow2026!"
)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS clientes_limpios(
    idcliente INTEGER PRIMARY KEY,
    rut TEXT,
    nombre TEXT,
    apellido_paterno TEXT,
    apellido_materno TEXT,
    fecha_registro DATE,
    telefono_cifrado TEXT,
    email_cifrado TEXT,
    estado_registro TEXT,
    detalle TEXT,
    fecha_carga TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()

print("Tabla creada")

conn.close()