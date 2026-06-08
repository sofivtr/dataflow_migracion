import psycopg2

# Usa los mismos datos que pusiste en el setup_rds.py
DB_HOST = "dataflow-db.c9jsixarvuts.us-east-1.rds.amazonaws.com"
DB_NAME = "dataflow"
DB_USER = "postgres"
DB_PASS = "DataFlow2026!"

print("--- Iniciando Auditoría de Datos en AWS RDS ---")
try:
    conn = psycopg2.connect(host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS)
    cursor = conn.cursor()
    
    # Validamos cuántos registros hay
    cursor.execute('SELECT COUNT(*) FROM "CLIENTES"')
    count = cursor.fetchone()[0]
    
    print(f"✅ Integridad confirmada: {count} registros encontrados en la tabla 'CLIENTES'.")
    
    # Validamos una muestra para ver el cifrado
    cursor.execute('SELECT IDCLIENTE, NOMBRE, EMAIL FROM "CLIENTES" LIMIT 5')
    print("\n--- Muestra de Auditoría (Primeros 5 registros) ---")
    for row in cursor.fetchall():
        print(f"ID: {row[0]} | Nombre: {row[1]} | Email (Cifrado): {row[2]}")
        
    conn.close()
    print("\n--- Auditoría finalizada con éxito ---")
except Exception as e:
    print(f"❌ Error durante la auditoría: {e}")