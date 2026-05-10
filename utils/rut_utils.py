import re

RUT_INVALIDO = "XX.XXX.XXX-X"


def _calcular_dv(cuerpo: str) -> str:
    # Calcula el dígito verificador de la parte numérica del RUT.
    serie = [2, 3, 4, 5, 6, 7]
    suma = 0
    for i, digito in enumerate(reversed(cuerpo)):
        suma += int(digito) * serie[i % len(serie)]
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def formatear_rut(rut_raw) -> str:
    # Recibe un RUT en cualquier formato y retorna XX.XXX.XXX-X.
    # Si el RUT es inválido o no se puede interpretar, retorna RUT_INVALIDO.
    #
    # Ejemplos de entrada válida:
    #   '12.345.678-K'   → '12.345.678-K'
    #   '12345678K'      → '12.345.678-K'
    #   '00000012345678K'→ '12.345.678-K'  (ceros extra al inicio)
    #   '86462518-9'     → '86.462.518-9'
    #
    # Ejemplos de entrada inválida:
    #   '83.854.4177'    → 'XX.XXX.XXX-X'  (dígito verificador incorrecto)
    #   None             → 'XX.XXX.XXX-X'
    #   ''               → 'XX.XXX.XXX-X'
    if not rut_raw:
        return RUT_INVALIDO

    # Limpiar: sacar puntos, espacios; pasar a mayúscula
    limpio = re.sub(r"[.\s]", "", str(rut_raw).strip().upper())

    # El guion separa cuerpo de DV; si no hay guion, el último carácter es el DV
    if "-" in limpio:
        partes = limpio.split("-")
        cuerpo = partes[0]
        dv     = partes[1]
    else:
        cuerpo = limpio[:-1]
        dv     = limpio[-1]

    # Quitar ceros a la izquierda que Oracle a veces agrega
    cuerpo = cuerpo.lstrip("0")

    # Validaciones básicas
    if not cuerpo.isdigit():
        return RUT_INVALIDO
    if not (7 <= len(cuerpo) <= 8):
        return RUT_INVALIDO
    if dv not in [str(i) for i in range(10)] + ["K"]:
        return RUT_INVALIDO

    # Verificar dígito verificador
    if _calcular_dv(cuerpo) != dv:
        return RUT_INVALIDO

    # Formatear con puntos y guion
    numero = int(cuerpo)
    cuerpo_formateado = f"{numero:,}".replace(",", ".")
    return f"{cuerpo_formateado}-{dv}"


# Prueba rápida al ejecutar directamente
if __name__ == "__main__":
    casos = [
        ("12.345.678-K", "válido bien formateado"),
        ("12345678K",    "válido sin puntos ni guion"),
        ("00000012345678K", "válido con ceros extra"),
        ("86462518-9",   "válido sin puntos"),
        ("83.854.4177",  "DV incorrecto"),
        ("77.762.126K",  "sin guion, DV=K"),
        (None,           "nulo"),
        ("abcdef",       "texto"),
    ]
    print("─── Test rut_utils ───")
    for rut, descripcion in casos:
        resultado = formatear_rut(rut)
        print(f"  {str(rut):<22} → {resultado:<18}  ({descripcion})")
