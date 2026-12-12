"""Punto de entrada de la aplicación de cifrado por bloques (DES y AES)."""

import sys
from PySide6.QtWidgets import QApplication

from interfaz import VentanaPrincipal


def iniciar_app(algoritmo_inicial: str = "AES") -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    ventana = VentanaPrincipal(algoritmo_inicial=algoritmo_inicial)
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    algo = sys.argv[1].upper() if len(sys.argv) > 1 and sys.argv[1].upper() in ("AES", "DES") else "AES"
    raise SystemExit(iniciar_app(algo))
