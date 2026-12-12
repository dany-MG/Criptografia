"""Lógica de cifrado y descifrado por bloques (DES y AES) con PyCryptodome.

Este módulo reúne de forma directa todas las funciones criptográficas:
1. Validación de la llave (K) y del vector de inicialización (C0).
2. Lectura y reconstrucción de archivos BMP conservando intacto el encabezado.
3. Instanciación de DES y AES en los modos ECB, CBC, CFB, OFB y CTR.
4. Generación de nombres de salida según la convención de la práctica.
"""

from pathlib import Path
import secrets
import string
import struct
from time import perf_counter

from Crypto.Cipher import AES, DES
from Crypto.Util.Padding import pad, unpad

# Longitud exacta en bytes para la llave (K), el vector (C0) y cada bloque.
TAMANO_BLOQUE = {
    "AES": 16,
    "DES": 8,
}

MODOS_OPERACION = ("ECB", "CBC", "CFB", "OFB", "CTR")

DESCRIPCION_MODO = {
    "ECB": "Cifra cada bloque por separado; no usa C0 y conserva patrones visuales.",
    "CBC": "Combina cada bloque con XOR del bloque cifrado anterior; C0 inicia la cadena.",
    "CFB": "Realimenta el bloque cifrado al cifrador (segmento de 8 bits) a partir de C0.",
    "OFB": "Genera un flujo de salida cifrando C0 de forma iterativa y aplicando XOR.",
    "CTR": "Cifra un contador inicializado en C0 que se incrementa por bloque y aplica XOR.",
}


def generar_valor_aleatorio(tamano_bytes: int, es_hex: bool) -> str:
    """Genera una llave o vector C0 aleatorio de la longitud exacta en bytes."""
    if es_hex:
        return secrets.token_hex(tamano_bytes).upper()
    caracteres = string.ascii_letters + string.digits
    return "".join(secrets.choice(caracteres) for _ in range(tamano_bytes))


def texto_a_bytes(texto: str, es_hex: bool) -> bytes:
    """Convierte el texto escrito por el usuario a bytes (UTF-8 o hexadecimal)."""
    if not es_hex:
        return texto.encode("utf-8")

    limpio = texto.strip().replace(" ", "").replace(":", "").replace("-", "")
    if limpio.lower().startswith("0x"):
        limpio = limpio[2:]
    if not limpio:
        return b""
    if len(limpio) % 2 != 0:
        raise ValueError("El valor hexadecimal debe tener un número par de dígitos (2 dígitos = 1 byte).")
    try:
        return bytes.fromhex(limpio)
    except ValueError as exc:
        raise ValueError("Usa únicamente dígitos hexadecimales válidos (0-9 y A-F).") from exc


def validar_entradas(
    ruta_archivo: str,
    algoritmo: str,
    modo: str,
    llave_texto: str,
    c0_texto: str,
    es_hex: bool,
) -> tuple[bytes, bytes | None]:
    """Valida el archivo, la llave (K) y el vector C0 antes de cifrar o descifrar."""
    if not ruta_archivo or not Path(ruta_archivo).is_file():
        raise ValueError("Selecciona un archivo de entrada válido antes de continuar.")

    if Path(ruta_archivo).stat().st_size == 0:
        raise ValueError("El archivo de entrada está vacío.")

    requerido = TAMANO_BLOQUE[algoritmo]

    llave = texto_a_bytes(llave_texto, es_hex)
    if len(llave) != requerido:
        raise ValueError(
            f"La llave (K) para {algoritmo} debe medir exactamente {requerido} bytes "
            f"(actual: {len(llave)} bytes)."
        )

    if modo == "ECB":
        return llave, None

    c0 = texto_a_bytes(c0_texto, es_hex)
    if len(c0) != requerido:
        raise ValueError(
            f"El vector de inicialización (C0) para {algoritmo} en modo {modo} debe medir "
            f"exactamente {requerido} bytes (actual: {len(c0)} bytes)."
        )

    return llave, c0


def construir_nombre_salida(ruta_entrada: Path, operacion: str, modo: str) -> Path:
    """Genera el nombre de salida: <nombre>_<e|d><MODO><extension>.

    Ejemplos:
        image.bmp      -> image_eCBC.bmp
        image_eCBC.bmp -> image_eCBC_dCBC.bmp
    """
    letra = "e" if operacion == "cifrar" else "d"
    nuevo_nombre = f"{ruta_entrada.stem}_{letra}{modo.upper()}{ruta_entrada.suffix}"
    return ruta_entrada.with_name(nuevo_nombre)


def leer_info_bmp(datos: bytes) -> dict | None:
    """Lee el encabezado de una imagen BMP; devuelve None si el archivo no es BMP."""
    if len(datos) < 54 or datos[:2] != b"BM":
        return None

    inicio_pixeles = struct.unpack_from("<I", datos, 10)[0]
    if inicio_pixeles < 54 or inicio_pixeles >= len(datos):
        return None

    ancho, alto = struct.unpack_from("<ii", datos, 18)
    bits_por_pixel = struct.unpack_from("<H", datos, 28)[0]
    compresion = struct.unpack_from("<I", datos, 30)[0]

    # Tamaño esperado del arreglo de píxeles en un BMP sin compresión (cada fila se alinea a 4 B).
    pixeles_esperados = None
    if compresion == 0 and ancho > 0 and alto != 0 and bits_por_pixel > 0:
        bytes_por_fila = ((ancho * bits_por_pixel + 31) // 32) * 4
        pixeles_esperados = bytes_por_fila * abs(alto)

    return {
        "inicio_pixeles": inicio_pixeles,
        "ancho": ancho,
        "alto": abs(alto),
        "bits": bits_por_pixel,
        "pixeles_esperados": pixeles_esperados,
    }


def crear_cifrador(algoritmo: str, modo: str, llave: bytes, c0: bytes | None):
    """Crea y devuelve el objeto cifrador de PyCryptodome con los parámetros del modo."""
    modulo = AES if algoritmo == "AES" else DES

    if modo == "ECB":
        return modulo.new(llave, modulo.MODE_ECB)
    if modo == "CBC":
        return modulo.new(llave, modulo.MODE_CBC, iv=c0)
    if modo == "CFB":
        return modulo.new(llave, modulo.MODE_CFB, iv=c0, segment_size=8)
    if modo == "OFB":
        return modulo.new(llave, modulo.MODE_OFB, iv=c0)
    if modo == "CTR":
        # nonce vacío para usar los 8 o 16 bytes completos de C0 como valor inicial del contador.
        return modulo.new(llave, modulo.MODE_CTR, nonce=b"", initial_value=c0)

    raise ValueError(f"Modo de operación no soportado: {modo}")


def _transformar_pixeles_bmp(
    pixeles: bytes,
    algoritmo: str,
    modo: str,
    operacion: str,
    llave: bytes,
    c0: bytes | None,
    pixeles_esperados: int | None,
) -> bytes:
    """Cifra o descifra únicamente los bytes de píxeles de una imagen BMP."""
    cifrador = crear_cifrador(algoritmo, modo, llave, c0)
    bloque = TAMANO_BLOQUE[algoritmo]

    # Los modos CFB, OFB y CTR operan como cifradores de flujo (no requieren relleno).
    if modo in ("CFB", "OFB", "CTR"):
        return cifrador.encrypt(pixeles) if operacion == "cifrar" else cifrador.decrypt(pixeles)

    # Modos por bloque (ECB y CBC): requieren longitud múltiplo del tamaño de bloque.
    if operacion == "cifrar":
        if len(pixeles) % bloque != 0:
            pixeles = pad(pixeles, bloque)
        return cifrador.encrypt(pixeles)

    # Descifrado ECB / CBC sobre BMP: tolera imágenes editadas o descifrado cruzado sin fallar.
    largo_original = len(pixeles)
    residuo = largo_original % bloque
    if residuo != 0:
        pixeles_ajustados = pixeles + b"\x00" * (bloque - residuo)
        return cifrador.decrypt(pixeles_ajustados)[:largo_original]

    descifrado = cifrador.decrypt(pixeles)
    if pixeles_esperados is not None and 0 < (len(descifrado) - pixeles_esperados) < bloque:
        descifrado = descifrado[:pixeles_esperados]
    return descifrado


def procesar_archivo(
    ruta_entrada: Path,
    algoritmo: str,
    modo: str,
    operacion: str,
    llave: bytes,
    c0: bytes | None,
) -> dict:
    """Lee el archivo de entrada, aplica cifrado o descifrado y guarda el archivo resultante."""
    inicio = perf_counter()
    datos = ruta_entrada.read_bytes()
    ruta_salida = construir_nombre_salida(ruta_entrada, operacion, modo)
    info_bmp = leer_info_bmp(datos)

    if info_bmp is not None:
        corte = info_bmp["inicio_pixeles"]
        cabecera = bytearray(datos[:corte])
        pixeles = datos[corte:]

        pixeles_nuevos = _transformar_pixeles_bmp(
            pixeles, algoritmo, modo, operacion, llave, c0, info_bmp["pixeles_esperados"]
        )
        # Actualizamos el tamaño total (bfSize) en la cabecera BMP.
        struct.pack_into("<I", cabecera, 2, len(cabecera) + len(pixeles_nuevos))
        ruta_salida.write_bytes(bytes(cabecera) + pixeles_nuevos)

        bytes_procesados = len(pixeles_nuevos)
        bytes_cabecera = len(cabecera)
    else:
        cifrador = crear_cifrador(algoritmo, modo, llave, c0)
        bloque = TAMANO_BLOQUE[algoritmo]

        if modo in ("CFB", "OFB", "CTR"):
            salida = cifrador.encrypt(datos) if operacion == "cifrar" else cifrador.decrypt(datos)
        elif operacion == "cifrar":
            salida = cifrador.encrypt(pad(datos, bloque))
        else:
            if len(datos) % bloque != 0:
                raise ValueError(f"El archivo debe ser múltiplo de {bloque} bytes para descifrar en {modo}.")
            crudo = cifrador.decrypt(datos)
            try:
                salida = unpad(crudo, bloque)
            except ValueError:
                salida = crudo

        ruta_salida.write_bytes(salida)
        bytes_procesados = len(salida)
        bytes_cabecera = 0

    return {
        "ruta_salida": ruta_salida,
        "es_bmp": info_bmp is not None,
        "bytes_cabecera": bytes_cabecera,
        "bytes_procesados": bytes_procesados,
        "tiempo_ms": (perf_counter() - inicio) * 1000.0,
    }


def procesar_todos_los_modos(
    ruta_entrada: Path,
    algoritmo: str,
    operacion: str,
    llave: bytes,
    c0: bytes,
) -> list[dict]:
    """Ejecuta el proceso en los 5 modos (ECB, CBC, CFB, OFB y CTR) con la misma K y C0."""
    resultados = []
    for modo in MODOS_OPERACION:
        vector = None if modo == "ECB" else c0
        resultados.append(procesar_archivo(ruta_entrada, algoritmo, modo, operacion, llave, vector))
    return resultados
