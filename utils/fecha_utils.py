import re
from dateutil import parser as dateutil_parser

FECHA_INVALIDA = "NO DISPONIBLE"


def normalizar_fecha(fecha_raw) -> str:
    # Convierte una fecha en cualquier formato a ISO 8601 (AAAA-MM-DD).
    # Retorna FECHA_INVALIDA si no es posible interpretar la fecha.
    #
    # Formatos que reconoce automáticamente:
    #   DD/MM/AAAA  → '15/01/2024'
    #   MM-DD-AAAA  → '01-15-2024'
    #   AAAA-MM-DD  → '2024-01-15'  (ya está bien, se devuelve igual)
    #   DDMMAAAA    → '09012018'     (sin separadores, día primero)
    #   MMDDAAAA    → '01092018'     (sin separadores, mes primero)
    #   DD-MM-AAAA  → '09-01-2018'
    #
    # Retorna:
    #   str con formato 'AAAA-MM-DD' o FECHA_INVALIDA
    if not fecha_raw or str(fecha_raw).strip() == "":
        return FECHA_INVALIDA

    fecha_str = str(fecha_raw).strip()

    # Ya está en ISO 8601 → devolver directamente
    if re.match(r"^\d{4}-\d{2}-\d{2}$", fecha_str):
        return fecha_str

    # Revisar primero si son 8 dígitos sin separadores (DDMMAAAA o MMDDAAAA)
    # Esto va ANTES de dateutil porque dateutil parsea "04232010" como año 423
    sin_sep = re.sub(r"[/\-\s]", "", fecha_str)
    if len(sin_sep) == 8 and sin_sep.isdigit():
        dd, mm, aaaa_d = sin_sep[0:2], sin_sep[2:4], sin_sep[4:8]
        MM, dd_m, aaaa_m = sin_sep[0:2], sin_sep[2:4], sin_sep[4:8]

        # Probar como DDMMAAAA
        try:
            dt = dateutil_parser.parse(f"{dd}/{mm}/{aaaa_d}", dayfirst=True)
            return dt.strftime("%Y-%m-%d")
        except Exception:
            pass

        # Probar como MMDDAAAA
        try:
            dt = dateutil_parser.parse(f"{dd_m}/{MM}/{aaaa_m}", dayfirst=True)
            return dt.strftime("%Y-%m-%d")
        except Exception:
            pass

        return FECHA_INVALIDA  # 8 dígitos pero ningún formato cuadró

    # Para fechas con separadores usar dateutil
    # dayfirst=True prioriza DD/MM/AAAA sobre MM/DD/AAAA
    try:
        dt = dateutil_parser.parse(fecha_str, dayfirst=True)
        # Rechazar años fuera de rango razonable
        if not (1900 <= dt.year <= 2100):
            return FECHA_INVALIDA
        return dt.strftime("%Y-%m-%d")
    except Exception:
        pass

    return FECHA_INVALIDA


# Prueba rápida al ejecutar directamente
if __name__ == "__main__":
    casos = [
        ("15/01/2024",  "DD/MM/AAAA"),
        ("01-15-2024",  "MM-DD-AAAA"),
        ("2024-01-15",  "ya es ISO 8601"),
        ("09-01-2018",  "DD-MM-AAAA ambiguo"),
        ("09012018",    "DDMMAAAA sin separadores"),
        ("11242014",    "MMDDAAAA sin separadores"),
        ("04232010",    "MMDDAAAA sin separadores"),
        ("06202009",    "MMDDAAAA sin separadores"),
        ("",            "vacío"),
        (None,          "nulo"),
    ]
    print("─── Test fecha_utils ───")
    for fecha, descripcion in casos:
        resultado = normalizar_fecha(fecha)
        print(f"  {str(fecha):<15} → {resultado:<14}  ({descripcion})")
