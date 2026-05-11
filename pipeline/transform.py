# Módulo TRANSFORM - Limpieza, validación y cifrado de datos
#
# Responsabilidades:
# - Validar y formatear RUT
# - Normalizar fechas a ISO 8601
# - Cifrar campos sensibles (Email, Teléfono)
# - Retornar registros procesados o None si rechazados

from typing import Optional, Dict, Tuple
from utils.rut_utils import formatear_rut, RUT_INVALIDO
from utils.fecha_utils import normalizar_fecha, FECHA_INVALIDA
from utils.cifrado_utils import cifrar


class RegistroRechazado(Exception):
    # Excepción para registros que no pasaron validación.
    pass


def procesar_cliente(fila: Tuple) -> Optional[Tuple]:
    # Procesa un registro de cliente aplicando validaciones y transformaciones.
    # Argumentos: fila con (id_cli, rut, nom, ape_p, ape_m, tel, mail, dir, ciu, cp, fecha).
    # Returns: Tupla procesada incluyendo estado y detalle.
    id_cli, rut, nom, ape_p, ape_m, tel, mail, dir, ciu, cp, fecha = fila

    cambios_aplicados = []

    # PASO 0: Normalización de nombre/apellidos cuando vienen combinados por comas
    nombre = nom
    apellido_paterno = ape_p
    apellido_materno = ape_m
    if nombre and (not apellido_paterno) and (not apellido_materno):
        partes = [p.strip() for p in str(nombre).split(',') if p and p.strip()]
        if len(partes) >= 2:
            nombre = partes[0]
            apellido_paterno = partes[1]
            apellido_materno = partes[2] if len(partes) >= 3 else None
            cambios_aplicados.append("Se separó el nombre")

    # PASO 1: Validación de RUT
    estado_registro = 'Sin cambios'
    detalle = 'Sin detalles'
    rut_limpio = formatear_rut(rut)

    if not rut or str(rut).strip() == "":
        estado_registro = 'Descartado'
        detalle = "RUT vacío"
        rut_limpio = None
    elif rut_limpio == RUT_INVALIDO:
        estado_registro = 'Descartado'
        detalle = "RUT inválido"
        rut_limpio = rut
    elif str(rut).strip() != rut_limpio:
        cambios_aplicados.append("Se formateó el RUT")

    # PASO 2: Normalización de Fecha (ISO 8601)
    fecha_limpia = normalizar_fecha(fecha)
    if fecha_limpia != FECHA_INVALIDA and str(fecha).strip() != fecha_limpia:
        cambios_aplicados.append("Se normalizó la fecha")
    if fecha_limpia == FECHA_INVALIDA:
        fecha_limpia = fecha

    # Clasificar estado y detalle antes de cifrar
    if estado_registro != 'Descartado' and cambios_aplicados:
        estado_registro = 'Transformado'
        detalle = "; ".join(cambios_aplicados)

    # PASO 3: Cifrado Ético (AES-256)
    tel_cifrado = cifrar(tel)
    mail_cifrado = cifrar(mail)

    # PASO 4: Retornar registro procesado con estado y detalle
    return (
        id_cli,
        rut_limpio,
        nombre,
        apellido_paterno,
        apellido_materno,
        tel_cifrado,
        mail_cifrado,
        dir,
        ciu,
        cp,
        fecha_limpia,
        estado_registro,
        detalle,
    )


def diagnosticar_cliente(fila: Tuple) -> Dict[str, str]:
    # Diagnostica qué campos de un cliente tienen problemas.
    # Útil para debugging sin rechazar el registro.
    # Returns: Dict con diagnósticos como {'rut': 'ok|error', 'fecha': 'ok|error', ...}.
    id_cli, rut, nom, ape_p, ape_m, tel, mail, dir, ciu, cp, fecha = fila
    
    diagnostico = {
        'id': id_cli,
        'rut': 'ok' if formatear_rut(rut) != RUT_INVALIDO else 'error',
        'fecha': 'ok' if normalizar_fecha(fecha) != FECHA_INVALIDA else 'error',
    }
    return diagnostico
