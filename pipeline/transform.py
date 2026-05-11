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
    # Returns: Tupla procesada incluyendo estado y motivo de rechazo.
    id_cli, rut, nom, ape_p, ape_m, tel, mail, dir, ciu, cp, fecha = fila
    
    estado_registro = 'Válido'
    motivo_rechazo = 'Registro válido'
    
    # PASO 1: Validación de RUT
    rut_limpio = formatear_rut(rut)
    if rut_limpio == RUT_INVALIDO:
        estado_registro = 'Rechazado'
        if not rut or str(rut).strip() == "":
            motivo_rechazo = "Campo RUT vacío"
            rut_limpio = None
        else:
            motivo_rechazo = "RUT inválido"
            rut_limpio = rut
    
    # PASO 2: Normalización de Fecha (ISO 8601)
    fecha_limpia = normalizar_fecha(fecha)
    if fecha_limpia == FECHA_INVALIDA:
        if estado_registro == 'Rechazado':
            motivo_rechazo = f"{motivo_rechazo}; Fecha inválida"
        else:
            estado_registro = 'Rechazado'
            motivo_rechazo = "Fecha inválida"
        fecha_limpia = fecha
    
    # PASO 3: Cifrado Ético (AES-256)
    tel_cifrado = cifrar(tel)
    mail_cifrado = cifrar(mail)
    
    # PASO 4: Retornar registro procesado con estado y motivo
    return (
        id_cli,
        rut_limpio,
        nom,
        ape_p,
        ape_m,
        tel_cifrado,
        mail_cifrado,
        dir,
        ciu,
        cp,
        fecha_limpia,
        estado_registro,
        motivo_rechazo,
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
