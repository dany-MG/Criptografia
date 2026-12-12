"""Paleta de colores, tipografía y hoja de estilos QSS de la interfaz."""

from PySide6.QtGui import QFontDatabase

COLORES = {
    "fondo": "#EDF0F4",
    "panel": "#F7F9FB",
    "blanco": "#FFFFFF",
    "suave": "#F2F5F8",
    "borde": "#D4DCE5",
    "borde_fuerte": "#B6C2D1",
    "texto": "#141C24",
    "texto_sec": "#435365",
    "texto_tenue": "#6B7C8E",
    "azul": "#1D4ED8",
    "azul_hover": "#1E40AF",
    "azul_activo": "#1E3A8A",
    "azul_suave": "#E9F0FE",
    "azul_borde": "#93B4F8",
    "verde": "#0F766E",
    "verde_suave": "#E6F4F1",
    "verde_borde": "#99D5CC",
    "rojo": "#B91C1C",
    "rojo_suave": "#FEF2F2",
    "rojo_borde": "#F5B8B8",
}


def fuente_ui() -> str:
    """Selecciona la mejor tipografía sans-serif instalada en el sistema."""
    disponibles = set(QFontDatabase.families())
    for nombre in ("Segoe UI Variable Text", "Segoe UI", "Calibri", "Arial"):
        if nombre in disponibles:
            return nombre
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family()


def fuente_mono() -> str:
    """Selecciona la mejor tipografía monoespaciada instalada en el sistema."""
    disponibles = set(QFontDatabase.families())
    for nombre in ("Cascadia Mono", "Consolas", "Courier New"):
        if nombre in disponibles:
            return nombre
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()


def obtener_estilos() -> str:
    """Devuelve la hoja de estilos QSS completa de la aplicación."""
    c = COLORES
    ui = fuente_ui()
    mono = fuente_mono()

    return f"""
    QMainWindow {{
        background-color: {c["fondo"]};
        color: {c["texto"]};
        font-family: "{ui}";
        font-size: 13px;
    }}
    QWidget {{
        color: {c["texto"]};
        font-family: "{ui}";
        font-size: 13px;
    }}

    QFrame#barraSuperior {{
        background-color: {c["blanco"]};
        border-bottom: 1px solid {c["borde"]};
    }}
    QFrame#barraSuperior QLabel {{ background-color: transparent; }}

    QLabel#tituloApp {{ font-size: 18px; font-weight: 600; color: {c["texto"]}; }}
    QLabel#subtituloApp {{ font-size: 12px; color: {c["texto_tenue"]}; }}
    QLabel#tituloSeccion {{ font-size: 13px; font-weight: 600; color: {c["texto"]}; background: transparent; }}
    QLabel#textoAyuda {{ font-size: 12px; color: {c["texto_sec"]}; background: transparent; }}
    QLabel#textoTenue {{ font-size: 12px; color: {c["texto_tenue"]}; background: transparent; }}
    QLabel#textoMono {{ font-family: "{mono}"; font-size: 12px; color: {c["texto"]}; background: transparent; }}

    QFrame#panelControl {{
        background-color: {c["panel"]};
        border-right: 1px solid {c["borde"]};
    }}

    QFrame#lineaDivisoria {{
        background-color: {c["borde"]};
        min-height: 1px;
        max-height: 1px;
    }}

    /* Selectores segmentados (Algoritmo, Operación, Modo, Formato) */
    QFrame#grupoSegmentos {{
        background-color: {c["suave"]};
        border: 1px solid {c["borde"]};
        border-radius: 6px;
    }}
    QPushButton[segmento="true"] {{
        background-color: transparent;
        color: {c["texto_sec"]};
        border: none;
        border-radius: 5px;
        padding: 6px 10px;
        font-weight: 500;
    }}
    QPushButton[segmento="true"]:hover {{
        color: {c["texto"]};
        background-color: #E7EDF4;
    }}
    QPushButton[segmento="true"]:checked {{
        background-color: {c["blanco"]};
        color: {c["azul"]};
        border: 1px solid {c["azul_borde"]};
        font-weight: 600;
    }}

    /* Cajas blancas internas del panel */
    QFrame#cajaArchivo {{
        background-color: {c["blanco"]};
        border: 1px dashed {c["borde_fuerte"]};
        border-radius: 6px;
    }}
    QFrame#cajaArchivo[cargado="true"] {{
        border: 1px solid {c["borde"]};
    }}
    QFrame#cajaSalida {{
        background-color: {c["blanco"]};
        border: 1px solid {c["borde"]};
        border-radius: 6px;
    }}

    /* Entradas de Llave (K) y Vector (C0) */
    QLineEdit#campoSecreto {{
        background-color: {c["blanco"]};
        color: {c["texto"]};
        border: 1px solid {c["borde_fuerte"]};
        border-radius: 6px;
        padding: 7px 10px;
        font-family: "{mono}";
        font-size: 13px;
    }}
    QLineEdit#campoSecreto:focus {{ border: 1px solid {c["azul"]}; }}
    QLineEdit#campoSecreto[estado="valido"] {{ border: 1px solid {c["verde"]}; }}
    QLineEdit#campoSecreto[estado="invalido"] {{ border: 1px solid {c["rojo"]}; background-color: #FFFDFD; }}
    QLineEdit#campoSecreto:disabled {{
        background-color: {c["suave"]};
        color: {c["texto_tenue"]};
        border: 1px solid {c["borde"]};
    }}

    /* Insignias de contador de bytes */
    QLabel#contadorBytes {{
        font-family: "{mono}";
        font-size: 11px;
        font-weight: 600;
        padding: 2px 7px;
        border-radius: 4px;
        background-color: {c["suave"]};
        color: {c["texto_tenue"]};
        border: 1px solid {c["borde"]};
    }}
    QLabel#contadorBytes[estado="valido"] {{
        background-color: {c["verde_suave"]};
        color: {c["verde"]};
        border: 1px solid {c["verde_borde"]};
    }}
    QLabel#contadorBytes[estado="invalido"] {{
        background-color: {c["rojo_suave"]};
        color: {c["rojo"]};
        border: 1px solid {c["rojo_borde"]};
    }}

    /* Botones */
    QPushButton#botonPrincipal {{
        background-color: {c["azul"]};
        color: #FFFFFF;
        border: none;
        border-radius: 6px;
        padding: 10px 16px;
        font-weight: 600;
    }}
    QPushButton#botonPrincipal:hover {{ background-color: {c["azul_hover"]}; }}
    QPushButton#botonPrincipal:pressed {{ background-color: {c["azul_activo"]}; }}

    QPushButton#botonSecundario {{
        background-color: {c["blanco"]};
        color: {c["texto"]};
        border: 1px solid {c["borde_fuerte"]};
        border-radius: 6px;
        padding: 7px 12px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton#botonSecundario:hover {{ background-color: {c["suave"]}; }}
    QPushButton#botonSecundario:disabled {{
        color: {c["texto_tenue"]};
        background-color: {c["suave"]};
        border-color: {c["borde"]};
    }}

    QPushButton#botonSutil {{
        background-color: transparent;
        color: {c["azul"]};
        border: 1px solid {c["azul_borde"]};
        border-radius: 5px;
        padding: 6px 10px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton#botonSutil:hover {{ background-color: {c["azul_suave"]}; }}
    QPushButton#botonSutil:disabled {{ color: {c["texto_tenue"]}; border-color: {c["borde"]}; }}

    /* Visores del comparador visual */
    QFrame#marcoVisor {{
        background-color: {c["blanco"]};
        border: 1px solid {c["borde"]};
        border-radius: 6px;
    }}
    QFrame#cabeceraVisor {{
        background-color: {c["panel"]};
        border-bottom: 1px solid {c["borde"]};
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
    }}
    QFrame#pieVisor {{
        background-color: {c["panel"]};
        border-top: 1px solid {c["borde"]};
        border-bottom-left-radius: 6px;
        border-bottom-right-radius: 6px;
    }}
    QLabel#lienzoImagen {{
        background-color: #FAFBFC;
        color: {c["texto_tenue"]};
        padding: 16px;
    }}

    /* Banner inferior de estado */
    QFrame#bannerEstado {{
        background-color: {c["blanco"]};
        border: 1px solid {c["borde"]};
        border-radius: 6px;
    }}
    QFrame#bannerEstado[tono="exito"] {{
        background-color: {c["verde_suave"]};
        border: 1px solid {c["verde_borde"]};
    }}
    QFrame#bannerEstado[tono="error"] {{
        background-color: {c["rojo_suave"]};
        border: 1px solid {c["rojo_borde"]};
    }}
    """
