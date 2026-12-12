"""Pruebas unitarias sencillas para el módulo cifrador.py."""

from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

import cifrador


def crear_bmp_prueba(ruta: Path, ancho: int = 100, alto: int = 99) -> Path:
    img = Image.new("RGB", (ancho, alto), (255, 255, 255))
    dibujo = ImageDraw.Draw(img)
    dibujo.ellipse((25, 20, 75, 70), fill=(225, 32, 32))
    img.save(ruta, format="BMP")
    return ruta


class PruebasCifrador(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.carpeta = Path(self._tmp.name)
        self.imagen = crear_bmp_prueba(self.carpeta / "image.bmp")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_validacion_longitudes_des_y_aes(self) -> None:
        k_des, c0_des = cifrador.validar_entradas(str(self.imagen), "DES", "CBC", "12345678", "ABCDEFGH", False)
        self.assertEqual((len(k_des), len(c0_des or b"")), (8, 8))

        k_aes, c0_aes = cifrador.validar_entradas(
            str(self.imagen), "AES", "CTR",
            "00112233445566778899AABBCCDDEEFF",
            "FFEEDDCCBBAA99887766554433221100",
            True,
        )
        self.assertEqual((len(k_aes), len(c0_aes or b"")), (16, 16))

        with self.assertRaises(ValueError):
            cifrador.validar_entradas(str(self.imagen), "DES", "CBC", "corta", "ABCDEFGH", False)

        # ECB no requiere vector C0
        _, c0_ecb = cifrador.validar_entradas(str(self.imagen), "AES", "ECB", "0123456789ABCDEF", "", False)
        self.assertIsNone(c0_ecb)

    def test_nombres_de_salida(self) -> None:
        cifrada = cifrador.construir_nombre_salida(Path("image.bmp"), "cifrar", "CBC")
        self.assertEqual(cifrada.name, "image_eCBC.bmp")

        descifrada = cifrador.construir_nombre_salida(cifrada, "descifrar", "CBC")
        self.assertEqual(descifrada.name, "image_eCBC_dCBC.bmp")

    def test_ida_y_vuelta_todos_los_modos_des_y_aes(self) -> None:
        original = self.imagen.read_bytes()
        casos = [
            ("AES", b"Clav3SeguraAES16", b"VectorInicialC00"),
            ("DES", b"ClaveDES", b"VectorC0"),
        ]
        for algoritmo, llave, c0 in casos:
            for modo in cifrador.MODOS_OPERACION:
                with self.subTest(algoritmo=algoritmo, modo=modo):
                    vec = None if modo == "ECB" else c0
                    res_cif = cifrador.procesar_archivo(self.imagen, algoritmo, modo, "cifrar", llave, vec)
                    self.assertEqual(res_cif["ruta_salida"].name, f"image_e{modo}.bmp")

                    res_des = cifrador.procesar_archivo(res_cif["ruta_salida"], algoritmo, modo, "descifrar", llave, vec)
                    self.assertEqual(res_des["ruta_salida"].name, f"image_e{modo}_d{modo}.bmp")
                    self.assertEqual(res_des["ruta_salida"].read_bytes(), original)

    def test_doble_cifrado_ofb_recupera_imagen(self) -> None:
        original = self.imagen.read_bytes()
        llave, c0 = b"Clav3SeguraAES16", b"VectorInicialC00"
        paso1 = cifrador.procesar_archivo(self.imagen, "AES", "OFB", "cifrar", llave, c0)
        paso2 = cifrador.procesar_archivo(paso1["ruta_salida"], "AES", "OFB", "cifrar", llave, c0)
        self.assertEqual(paso2["ruta_salida"].read_bytes(), original)

    def test_descifrado_cruzado_y_circulo_morado(self) -> None:
        llave, c0 = b"Clav3SeguraAES16", b"VectorInicialC00"
        cbc = cifrador.procesar_archivo(self.imagen, "AES", "CBC", "cifrar", llave, c0)
        cfb = cifrador.procesar_archivo(self.imagen, "AES", "CFB", "cifrar", llave, c0)

        # *_eCBC con OFB y *_eCFB con CBC
        cruzado1 = cifrador.procesar_archivo(cbc["ruta_salida"], "AES", "OFB", "descifrar", llave, c0)
        cruzado2 = cifrador.procesar_archivo(cfb["ruta_salida"], "AES", "CBC", "descifrar", llave, c0)
        self.assertEqual(cruzado1["ruta_salida"].name, "image_eCBC_dOFB.bmp")
        self.assertEqual(cruzado2["ruta_salida"].name, "image_eCFB_dCBC.bmp")

        # Dibujar círculo morado sobre *_eCBC.bmp y descifrar con CBC
        with Image.open(cbc["ruta_salida"]) as editada:
            ImageDraw.Draw(editada).ellipse((40, 35, 65, 60), fill=(155, 50, 255))
            editada.save(cbc["ruta_salida"], format="BMP")

        res_editada = cifrador.procesar_archivo(cbc["ruta_salida"], "AES", "CBC", "descifrar", llave, c0)
        with Image.open(res_editada["ruta_salida"]) as img_final:
            self.assertEqual(img_final.size, (100, 99))

    def test_lote_cinco_modos(self) -> None:
        resultados = cifrador.procesar_todos_los_modos(self.imagen, "DES", "cifrar", b"ClaveDES", b"VectorC0")
        self.assertEqual(len(resultados), 5)


if __name__ == "__main__":
    unittest.main()
