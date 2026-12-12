# Cifrador por bloques (DES y AES)

Aplicación de escritorio sencilla en Python para la práctica de **Cifrador por bloques (DES, AES)** con los modos **ECB, CBC, CFB, OFB y CTR**, usando **PyCryptodome** y **PySide6**.

## Estructura del proyecto

```text
practica_aes_des/
├── main.py                      # Inicia la aplicación (AES por defecto)
├── aes.py / des.py              # Accesos directos iniciando en AES o DES
├── cifrador.py                  # Validación, manejo de BMP y cifrado/descifrado con PyCryptodome
├── interfaz.py                  # Ventana principal de la interfaz gráfica
├── estilos.py                   # Paleta de colores y estilos QSS
├── imagen_prueba.bmp            # Imagen BMP de 24 bits lista para pruebas
├── diagramas/                   # 11 diagramas PNG de alta resolución para reportes
├── scripts/export_diagrams.py   # Script para regenerar los diagramas PNG
└── tests/test_cipher_engine.py  # Pruebas unitarias
```

## Funciones de PyCryptodome utilizadas (`cifrador.py`)

| Modo | Función en PyCryptodome | Parámetros |
| :--- | :--- | :--- |
| **ECB** | `modulo.new(llave, modulo.MODE_ECB)` | `llave` (DES: 8 B, AES: 16 B) |
| **CBC** | `modulo.new(llave, modulo.MODE_CBC, iv=c0)` | `llave`, `iv` ($C_0$ de 8 o 16 B) |
| **CFB** | `modulo.new(llave, modulo.MODE_CFB, iv=c0, segment_size=8)` | `llave`, `iv`, `segment_size=8` bits |
| **OFB** | `modulo.new(llave, modulo.MODE_OFB, iv=c0)` | `llave`, `iv` ($C_0$ de 8 o 16 B) |
| **CTR** | `modulo.new(llave, modulo.MODE_CTR, nonce=b"", initial_value=c0)` | `llave`, `nonce=b""`, `initial_value` ($C_0$ completo) |

## Ejecución

```powershell
# Iniciar la interfaz gráfica (AES por defecto)
.\.venv\Scripts\python.exe main.py

# Iniciar directamente en DES
.\.venv\Scripts\python.exe des.py

# Ejecutar pruebas automatizadas
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
