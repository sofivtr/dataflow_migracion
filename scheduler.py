# SCHEDULER.PY - Reloj Automático para el Pipeline
#
# Responsabilidades:
# - Ejecutar el main_async de forma programada y desatendida.
# - Para efectos de la evaluación, lo configuraremos cada 1 minuto
#   para que el profesor vea cómo se dispara solo.

import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime

# Importamos tu función principal
from main_async import procesar_flujo

async def ejecutar_migracion():
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] ¡Es la hora! Iniciando migración automática...")
    try:
        await procesar_flujo()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Migración finalizada. Esperando el siguiente ciclo...\n")
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Error en la ejecución automática: {e}\n")

async def main():
    print("=" * 60)
    print(" INICIANDO RELOJ AUTOMATIZADO (SCHEDULER) ")
    print(" El sistema enviará datos a AWS cada 1 MINUTO.")
    print(" Presiona Ctrl+C en la terminal para detenerlo.")
    print("=" * 60)

    # Crear el planificador asíncrono
    scheduler = AsyncIOScheduler()

    # Programar la tarea cada 1 minuto
    scheduler.add_job(ejecutar_migracion, 'interval', minutes=1)

    # Iniciar el reloj
    scheduler.start()

    # Ejecutar una vez inmediatamente para no esperar 1 minuto
    print("\nEjecutando primera migración ahora...")
    await ejecutar_migracion()

    # Mantener el programa vivo
    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        print("\nReloj detenido manualmente.")
        scheduler.shutdown()

if __name__ == '__main__':
    asyncio.run(main())