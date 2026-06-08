import psycopg2

# Asegúrate que estos datos sean idénticos a los de tu Lambda
DB_HOST = "dataflow-db.c9jsixarvuts.us-east-1.rds.amazonaws.com"
DB_NAME = "dataflow" # Nombre exacto de tu BD en AWS
DB_USER = "postgres"
DB_PASS = "DataFlow2026!"

print("Conectando a la base de datos...")
try:
    conn = psycopg2.connect(host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS)
    cursor = conn.cursor()
    
    # Usamos comillas dobles en "CLIENTES" para que Postgres no la cambie a minúsculas
    query = """
    CREATE TABLE IF NOT EXISTS "CLIENTES" (
        IDCLIENTE INTEGER PRIMARY KEY,
        RUT VARCHAR(20),
        NOMBRE VARCHAR(100),
        APELLIDOPATERNO VARCHAR(100),
        APELLIDOMATERNO VARCHAR(100),
        TELEFONO VARCHAR(255),
        EMAIL VARCHAR(255),
        DIRECCION VARCHAR(255),
        CIUDAD VARCHAR(100),
        CODIGOPOSTAL VARCHAR(20),
        FECHAREGISTRO VARCHAR(20)
    );
    """
    cursor.execute(query)
    conn.commit()
    print("✅ ¡Éxito! Tabla creada como 'CLIENTES'.")
    conn.close()
    
except Exception as e:
    print(f"❌ Error: {e}")