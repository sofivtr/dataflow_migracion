import base64
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

# Clave de 32 bytes → AES-256
# En producción esto va en un vault o variable de entorno, nunca en el código.
# Para el caso académico se declara aquí por simplicidad.
_CLAVE_SECRETA = "DataFlowInc2024SecretKey!@#$%^&*"
_IV            = b"DataFlowIV123456"   # 16 bytes, fijo para reproducibilidad


def _clave() -> bytes:
    return hashlib.sha256(_CLAVE_SECRETA.encode()).digest()


def cifrar(texto: str) -> str:
    # Cifra un texto con AES-256 CBC y retorna el resultado en base64.
    # Si el texto es None o vacío, retorna 'NO DISPONIBLE'.
    #
    # Uso: cifrar('usuario@ejemplo.com') → 'k7Hq2...==' (cadena base64)
    if not texto or str(texto).strip() == "":
        return "NO DISPONIBLE"

    cipher    = AES.new(_clave(), AES.MODE_CBC, _IV)
    encrypted = cipher.encrypt(pad(str(texto).encode("utf-8"), AES.block_size))
    return base64.b64encode(encrypted).decode("utf-8")


def descifrar(texto_cifrado: str) -> str:
    # Descifra un texto cifrado con cifrar().
    # Útil para verificar que el cifrado funciona correctamente.
    # Si el texto es 'NO DISPONIBLE' o vacío, lo retorna sin cambios.
    if not texto_cifrado or texto_cifrado == "NO DISPONIBLE":
        return texto_cifrado

    cipher    = AES.new(_clave(), AES.MODE_CBC, _IV)
    decrypted = unpad(
        cipher.decrypt(base64.b64decode(texto_cifrado)),
        AES.block_size
    )
    return decrypted.decode("utf-8")


# Prueba rápida al ejecutar directamente
if __name__ == "__main__":
    casos = [
        "+56912345678",
        "usuario@ejemplo.com",
        None,
        "",
    ]
    print("─── Test cifrado_utils ───")
    for valor in casos:
        cifrado    = cifrar(valor)
        descifrado = descifrar(cifrado)
        ok = "OK" if descifrado == (valor or "NO DISPONIBLE") else "ERROR"
        print(f"  Original:   {str(valor):<25}")
        print(f"  Cifrado:    {cifrado[:40]}...")
        print(f"  Descifrado: {descifrado}  {ok}")
        print()
