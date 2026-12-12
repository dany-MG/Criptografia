"""Interfaz gráfica de escritorio en PySide6 para el cifrador por bloques DES y AES."""

from pathlib import Path
import subprocess
import sys

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

import cifrador
from estilos import COLORES, obtener_estilos


def actualizar_estilo(widget: QWidget) -> None:
    """Reaplica el estilo QSS cuando cambia una propiedad dinámica (p. ej. estado)."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def cargar_pixmap(ruta: Path) -> QPixmap | None:
    """Abre cualquier imagen BMP (8, 24 o 32 bits) con Pillow y la convierte a QPixmap."""
    try:
        with Image.open(ruta) as img:
            rgba = img.convert("RGBA")
            w, h = rgba.size
            qimg = QImage(rgba.tobytes("raw", "RGBA"), w, h, w * 4, QImage.Format.Format_RGBA8888).copy()
            return QPixmap.fromImage(qimg)
    except Exception:
        return None


def formatear_tamano(num_bytes: int) -> str:
    """Formatea una cantidad de bytes a B, KB o MB."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


class VentanaPrincipal(QMainWindow):
    """Ventana principal: panel de control a la izquierda y comparador visual a la derecha."""

    def __init__(self, algoritmo_inicial: str = "AES") -> None:
        super().__init__()
        self.ruta_entrada: Path | None = None
        self.ruta_salida: Path | None = None
        self.carpeta_actual = str(Path.cwd())

        # Estado seleccionado por el usuario
        self.algoritmo = algoritmo_inicial
        self.operacion = "cifrar"
        self.modo = "CBC"
        self.es_hex = False

        # Referencias a las imágenes cargadas para reescalarlas si se cambia el tamaño de ventana
        self.pixmap_entrada: QPixmap | None = None
        self.pixmap_salida: QPixmap | None = None

        self.setWindowTitle("Cifrador por bloques — DES y AES")
        self.resize(1180, 790)
        self.setMinimumSize(980, 700)
        self.setAcceptDrops(True)
        self.setStyleSheet(obtener_estilos())

        self._construir_interfaz()
        self._sincronizar_interfaz()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------

    def _construir_interfaz(self) -> None:
        raiz = QWidget(self)
        self.setCentralWidget(raiz)
        layout_raiz = QVBoxLayout(raiz)
        layout_raiz.setContentsMargins(0, 0, 0, 0)
        layout_raiz.setSpacing(0)

        layout_raiz.addWidget(self._crear_barra_superior())

        cuerpo = QHBoxLayout()
        cuerpo.setContentsMargins(0, 0, 0, 0)
        cuerpo.setSpacing(0)
        cuerpo.addWidget(self._crear_panel_control())
        cuerpo.addWidget(self._crear_panel_comparador(), 1)
        layout_raiz.addLayout(cuerpo, 1)

    def _crear_selector(self, opciones: list[tuple[object, str]], inicial: object, al_cambiar) -> tuple[QFrame, dict]:
        """Crea una barra de botones segmentados reutilizable."""
        marco = QFrame()
        marco.setObjectName("grupoSegmentos")
        fila = QHBoxLayout(marco)
        fila.setContentsMargins(3, 3, 3, 3)
        fila.setSpacing(2)

        grupo = QButtonGroup(marco)
        grupo.setExclusive(True)
        botones = {}

        for valor, etiqueta in opciones:
            btn = QPushButton(etiqueta, marco)
            btn.setCheckable(True)
            btn.setProperty("segmento", True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda _ok, v=valor: al_cambiar(v))
            grupo.addButton(btn)
            fila.addWidget(btn)
            botones[valor] = btn
            if valor == inicial:
                btn.setChecked(True)

        return marco, botones

    def _crear_divisor(self) -> QFrame:
        linea = QFrame()
        linea.setObjectName("lineaDivisoria")
        return linea

    def _crear_barra_superior(self) -> QFrame:
        barra = QFrame()
        barra.setObjectName("barraSuperior")
        fila = QHBoxLayout(barra)
        fila.setContentsMargins(20, 10, 20, 10)
        fila.setSpacing(14)

        col_titulo = QVBoxLayout()
        col_titulo.setSpacing(1)
        titulo = QLabel("Cifrador por bloques")
        titulo.setObjectName("tituloApp")
        subtitulo = QLabel("Implementación con PyCryptodome para imágenes BMP y archivos")
        subtitulo.setObjectName("subtituloApp")
        col_titulo.addWidget(titulo)
        col_titulo.addWidget(subtitulo)

        etiqueta_algo = QLabel("Algoritmo")
        etiqueta_algo.setObjectName("textoTenue")
        selector_algo, _ = self._crear_selector(
            [("AES", "AES (16 B)"), ("DES", "DES (8 B)")],
            self.algoritmo,
            self._cambiar_algoritmo,
        )
        selector_algo.setFixedWidth(215)

        fila.addLayout(col_titulo)
        fila.addStretch(1)
        fila.addWidget(etiqueta_algo)
        fila.addWidget(selector_algo)
        return barra

    def _crear_panel_control(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panelControl")
        panel.setFixedWidth(438)

        col = QVBoxLayout(panel)
        col.setContentsMargins(20, 14, 20, 14)
        col.setSpacing(10)

        # 1. Operación (Cifrado / Descifrado)
        lbl_op = QLabel("Operación")
        lbl_op.setObjectName("tituloSeccion")
        sel_op, self.botones_operacion = self._crear_selector(
            [("cifrar", "Cifrado"), ("descifrar", "Descifrado")],
            self.operacion,
            self._cambiar_operacion,
        )
        col.addWidget(lbl_op)
        col.addWidget(sel_op)
        col.addWidget(self._crear_divisor())

        # 2. Archivo de entrada
        lbl_archivo = QLabel("Archivo de entrada")
        lbl_archivo.setObjectName("tituloSeccion")
        self.caja_archivo = QFrame()
        self.caja_archivo.setObjectName("cajaArchivo")
        fila_archivo = QHBoxLayout(self.caja_archivo)
        fila_archivo.setContentsMargins(12, 10, 12, 10)

        info_archivo = QVBoxLayout()
        info_archivo.setSpacing(2)
        self.lbl_nombre_archivo = QLabel("Ningún archivo seleccionado")
        self.lbl_nombre_archivo.setObjectName("textoMono")
        self.lbl_info_archivo = QLabel("Arrastra una imagen BMP aquí o usa el botón Seleccionar.")
        self.lbl_info_archivo.setObjectName("textoTenue")
        self.lbl_info_archivo.setWordWrap(True)
        info_archivo.addWidget(self.lbl_nombre_archivo)
        info_archivo.addWidget(self.lbl_info_archivo)

        btn_buscar = QPushButton("Seleccionar")
        btn_buscar.setObjectName("botonSecundario")
        btn_buscar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_buscar.clicked.connect(self._elegir_archivo)

        fila_archivo.addLayout(info_archivo, 1)
        fila_archivo.addWidget(btn_buscar)

        col.addWidget(lbl_archivo)
        col.addWidget(self.caja_archivo)
        col.addWidget(self._crear_divisor())

        # 3. Modo de operación
        lbl_modo = QLabel("Modo de operación")
        lbl_modo.setObjectName("tituloSeccion")
        sel_modo, _ = self._crear_selector(
            [(m, m) for m in cifrador.MODOS_OPERACION],
            self.modo,
            self._cambiar_modo,
        )
        self.lbl_desc_modo = QLabel("")
        self.lbl_desc_modo.setObjectName("textoAyuda")
        self.lbl_desc_modo.setWordWrap(True)

        col.addWidget(lbl_modo)
        col.addWidget(sel_modo)
        col.addWidget(self.lbl_desc_modo)
        col.addWidget(self._crear_divisor())

        # 4. Formato, Llave (K) y Vector de inicialización (C0)
        fila_fmt = QHBoxLayout()
        lbl_fmt = QLabel("Formato de entrada")
        lbl_fmt.setObjectName("textoTenue")
        sel_fmt, _ = self._crear_selector(
            [(False, "Texto (UTF-8)"), (True, "Hexadecimal")],
            self.es_hex,
            self._cambiar_formato,
        )
        sel_fmt.setFixedWidth(210)
        fila_fmt.addWidget(lbl_fmt)
        fila_fmt.addStretch(1)
        fila_fmt.addWidget(sel_fmt)
        col.addLayout(fila_fmt)

        # Llave K
        fila_lbl_k = QHBoxLayout()
        lbl_k = QLabel("Llave (K)")
        lbl_k.setObjectName("tituloSeccion")
        self.contador_k = QLabel("0 / 16 B")
        self.contador_k.setObjectName("contadorBytes")
        fila_lbl_k.addWidget(lbl_k)
        fila_lbl_k.addStretch(1)
        fila_lbl_k.addWidget(self.contador_k)

        fila_in_k = QHBoxLayout()
        fila_in_k.setSpacing(6)
        self.entrada_k = QLineEdit()
        self.entrada_k.setObjectName("campoSecreto")
        self.entrada_k.textChanged.connect(self._actualizar_contadores)

        self.btn_ocultar_k = QPushButton("Ocultar")
        self.btn_ocultar_k.setObjectName("botonSecundario")
        self.btn_ocultar_k.setCheckable(True)
        self.btn_ocultar_k.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ocultar_k.toggled.connect(self._alternar_visibilidad_k)

        btn_gen_k = QPushButton("Generar")
        btn_gen_k.setObjectName("botonSecundario")
        btn_gen_k.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_gen_k.clicked.connect(lambda: self._generar_aleatorio(self.entrada_k))

        fila_in_k.addWidget(self.entrada_k, 1)
        fila_in_k.addWidget(self.btn_ocultar_k)
        fila_in_k.addWidget(btn_gen_k)

        col.addLayout(fila_lbl_k)
        col.addLayout(fila_in_k)

        # Vector de inicialización C0
        fila_lbl_c0 = QHBoxLayout()
        lbl_c0 = QLabel("Vector de inicialización (C0)")
        lbl_c0.setObjectName("tituloSeccion")
        self.contador_c0 = QLabel("0 / 16 B")
        self.contador_c0.setObjectName("contadorBytes")
        fila_lbl_c0.addWidget(lbl_c0)
        fila_lbl_c0.addStretch(1)
        fila_lbl_c0.addWidget(self.contador_c0)

        fila_in_c0 = QHBoxLayout()
        fila_in_c0.setSpacing(6)
        self.entrada_c0 = QLineEdit()
        self.entrada_c0.setObjectName("campoSecreto")
        self.entrada_c0.textChanged.connect(self._actualizar_contadores)

        self.btn_gen_c0 = QPushButton("Generar")
        self.btn_gen_c0.setObjectName("botonSecundario")
        self.btn_gen_c0.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_gen_c0.clicked.connect(lambda: self._generar_aleatorio(self.entrada_c0))

        fila_in_c0.addWidget(self.entrada_c0, 1)
        fila_in_c0.addWidget(self.btn_gen_c0)

        self.lbl_nota_c0 = QLabel("El modo ECB no utiliza vector de inicialización (C0).")
        self.lbl_nota_c0.setObjectName("textoTenue")

        col.addLayout(fila_lbl_c0)
        col.addLayout(fila_in_c0)
        col.addWidget(self.lbl_nota_c0)
        col.addWidget(self._crear_divisor())

        # 5. Salida y botones de ejecución
        caja_salida = QFrame()
        caja_salida.setObjectName("cajaSalida")
        col_salida = QVBoxLayout(caja_salida)
        col_salida.setContentsMargins(11, 8, 11, 8)
        col_salida.setSpacing(2)
        lbl_out_tit = QLabel("Nombre del archivo de salida")
        lbl_out_tit.setObjectName("textoTenue")
        self.lbl_nombre_salida = QLabel("Selecciona un archivo de entrada")
        self.lbl_nombre_salida.setObjectName("textoMono")
        col_salida.addWidget(lbl_out_tit)
        col_salida.addWidget(self.lbl_nombre_salida)

        self.btn_ejecutar = QPushButton("Cifrar archivo")
        self.btn_ejecutar.setObjectName("botonPrincipal")
        self.btn_ejecutar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ejecutar.clicked.connect(self._ejecutar_modo_actual)

        self.btn_todos = QPushButton("Cifrar con los 5 modos (ECB, CBC, CFB, OFB, CTR)")
        self.btn_todos.setObjectName("botonSecundario")
        self.btn_todos.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_todos.clicked.connect(self._ejecutar_todos_los_modos)

        col.addWidget(caja_salida)
        col.addWidget(self.btn_ejecutar)
        col.addWidget(self.btn_todos)
        col.addStretch(1)
        return panel

    def _crear_visor(self, titulo: str, texto_vacio: str) -> tuple[QFrame, QLabel, QLabel, QLabel]:
        """Crea una tarjeta de vista previa con encabezado, lienzo de imagen y pie."""
        marco = QFrame()
        marco.setObjectName("marcoVisor")
        col = QVBoxLayout(marco)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        cab = QFrame()
        cab.setObjectName("cabeceraVisor")
        fila_cab = QHBoxLayout(cab)
        fila_cab.setContentsMargins(12, 8, 12, 8)
        lbl_tit = QLabel(titulo)
        lbl_tit.setObjectName("tituloSeccion")
        lbl_meta = QLabel("Sin cargar")
        lbl_meta.setObjectName("textoTenue")
        fila_cab.addWidget(lbl_tit)
        fila_cab.addStretch(1)
        fila_cab.addWidget(lbl_meta)

        lienzo = QLabel(texto_vacio)
        lienzo.setObjectName("lienzoImagen")
        lienzo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lienzo.setWordWrap(True)
        lienzo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

        pie = QFrame()
        pie.setObjectName("pieVisor")
        fila_pie = QHBoxLayout(pie)
        fila_pie.setContentsMargins(12, 7, 12, 7)
        lbl_pie = QLabel("—")
        lbl_pie.setObjectName("textoMono")
        fila_pie.addWidget(lbl_pie)

        col.addWidget(cab)
        col.addWidget(lienzo, 1)
        col.addWidget(pie)
        return marco, lbl_meta, lienzo, lbl_pie

    def _crear_panel_comparador(self) -> QWidget:
        panel = QWidget()
        col = QVBoxLayout(panel)
        col.setContentsMargins(20, 18, 20, 18)
        col.setSpacing(14)

        barra = QHBoxLayout()
        titulo = QLabel("Comparador visual")
        titulo.setObjectName("tituloSeccion")

        self.btn_usar_resultado = QPushButton("Usar resultado como entrada")
        self.btn_usar_resultado.setObjectName("botonSutil")
        self.btn_usar_resultado.setEnabled(False)
        self.btn_usar_resultado.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_usar_resultado.clicked.connect(self._usar_resultado_como_entrada)

        self.btn_abrir_carpeta = QPushButton("Abrir carpeta")
        self.btn_abrir_carpeta.setObjectName("botonSecundario")
        self.btn_abrir_carpeta.setEnabled(False)
        self.btn_abrir_carpeta.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_abrir_carpeta.clicked.connect(self._abrir_carpeta)

        barra.addWidget(titulo)
        barra.addStretch(1)
        barra.addWidget(self.btn_usar_resultado)
        barra.addWidget(self.btn_abrir_carpeta)
        col.addLayout(barra)

        visores = QHBoxLayout()
        visores.setSpacing(14)
        marco_in, self.meta_entrada, self.lienzo_entrada, self.pie_entrada = self._crear_visor(
            "Entrada", "Selecciona o arrastra una imagen BMP para comenzar."
        )
        marco_out, self.meta_salida, self.lienzo_salida, self.pie_salida = self._crear_visor(
            "Resultado", "Aquí aparecerá la imagen cifrada o descifrada."
        )
        visores.addWidget(marco_in, 1)
        visores.addWidget(marco_out, 1)
        col.addLayout(visores, 1)

        self.banner_estado = QFrame()
        self.banner_estado.setObjectName("bannerEstado")
        fila_estado = QHBoxLayout(self.banner_estado)
        fila_estado.setContentsMargins(12, 9, 12, 9)
        self.lbl_estado = QLabel("Listo. Selecciona un archivo e ingresa la llave K y el vector C0.")
        self.lbl_estado.setWordWrap(True)
        fila_estado.addWidget(self.lbl_estado)
        col.addWidget(self.banner_estado)
        return panel

    # ------------------------------------------------------------------
    # Sincronización y validación en vivo
    # ------------------------------------------------------------------

    def _cambiar_algoritmo(self, valor: str) -> None:
        self.algoritmo = valor
        self._sincronizar_interfaz()

    def _cambiar_operacion(self, valor: str) -> None:
        self.operacion = valor
        self._sincronizar_interfaz()

    def _cambiar_modo(self, valor: str) -> None:
        self.modo = valor
        self._sincronizar_interfaz()

    def _cambiar_formato(self, es_hex: bool) -> None:
        self.es_hex = es_hex
        self._sincronizar_interfaz()

    def _alternar_visibilidad_k(self, ocultar: bool) -> None:
        modo_eco = QLineEdit.EchoMode.Password if ocultar else QLineEdit.EchoMode.Normal
        self.entrada_k.setEchoMode(modo_eco)
        self.btn_ocultar_k.setText("Mostrar" if ocultar else "Ocultar")

    def _generar_aleatorio(self, campo: QLineEdit) -> None:
        tamano = cifrador.TAMANO_BLOQUE[self.algoritmo]
        campo.setText(cifrador.generar_valor_aleatorio(tamano, self.es_hex))

    def _sincronizar_interfaz(self) -> None:
        requerido = cifrador.TAMANO_BLOQUE[self.algoritmo]
        usa_c0 = self.modo != "ECB"

        self.lbl_desc_modo.setText(cifrador.DESCRIPCION_MODO[self.modo])
        self.entrada_c0.setEnabled(usa_c0)
        self.btn_gen_c0.setEnabled(usa_c0)
        self.lbl_nota_c0.setVisible(not usa_c0)

        pista = f"{requerido * 2} dígitos hex ({requerido} B)" if self.es_hex else f"{requerido} bytes en texto UTF-8"
        self.entrada_k.setPlaceholderText(pista)
        self.entrada_c0.setPlaceholderText(pista)

        verbo = "Cifrar" if self.operacion == "cifrar" else "Descifrar"
        self.btn_ejecutar.setText(f"{verbo} archivo")
        self.btn_todos.setVisible(self.operacion == "cifrar")

        if self.ruta_entrada is not None:
            salida = cifrador.construir_nombre_salida(self.ruta_entrada, self.operacion, self.modo)
            self.lbl_nombre_salida.setText(salida.name)
        else:
            self.lbl_nombre_salida.setText("Selecciona un archivo de entrada")

        self._actualizar_contadores()

    def _evaluar_campo(self, campo: QLineEdit, contador: QLabel, activo: bool) -> None:
        if not activo:
            contador.setText("No aplica")
            campo.setProperty("estado", "neutro")
            contador.setProperty("estado", "neutro")
            actualizar_estilo(campo)
            actualizar_estilo(contador)
            return

        requerido = cifrador.TAMANO_BLOQUE[self.algoritmo]
        texto = campo.text()
        if not texto:
            contador.setText(f"0 / {requerido} B")
            estado = "neutro"
        else:
            try:
                cantidad = len(cifrador.texto_a_bytes(texto, self.es_hex))
                contador.setText(f"{cantidad} / {requerido} B")
                estado = "valido" if cantidad == requerido else "invalido"
            except ValueError:
                contador.setText("Hex inválido")
                estado = "invalido"

        campo.setProperty("estado", estado)
        contador.setProperty("estado", estado)
        actualizar_estilo(campo)
        actualizar_estilo(contador)

    def _actualizar_contadores(self) -> None:
        self._evaluar_campo(self.entrada_k, self.contador_k, activo=True)
        self._evaluar_campo(self.entrada_c0, self.contador_c0, activo=(self.modo != "ECB"))

    def _mostrar_estado(self, mensaje: str, tono: str = "neutro") -> None:
        colores = {"neutro": COLORES["texto_sec"], "exito": COLORES["verde"], "error": COLORES["rojo"]}
        self.banner_estado.setProperty("tono", tono)
        self.lbl_estado.setStyleSheet(f"color: {colores[tono]}; background: transparent; font-size: 12px;")
        self.lbl_estado.setText(mensaje)
        actualizar_estilo(self.banner_estado)

    # ------------------------------------------------------------------
    # Manejo de archivos, vistas previas y ejecución
    # ------------------------------------------------------------------

    def _elegir_archivo(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo de entrada", self.carpeta_actual, "Imágenes BMP (*.bmp);;Todos (*.*)"
        )
        if ruta:
            self.cargar_archivo(Path(ruta))

    def cargar_archivo(self, ruta: Path) -> None:
        if not ruta.is_file():
            self._mostrar_estado("No se pudo abrir el archivo seleccionado.", "error")
            return

        self.ruta_entrada = ruta
        self.ruta_salida = None
        self.carpeta_actual = str(ruta.parent)

        datos = ruta.read_bytes()
        info = cifrador.leer_info_bmp(datos)
        self.lbl_nombre_archivo.setText(ruta.name)
        if info:
            pixeles_len = len(datos) - info["inicio_pixeles"]
            self.lbl_info_archivo.setText(
                f"BMP {info['ancho']} × {info['alto']} px, {info['bits']} bits "
                f"(cabecera: {info['inicio_pixeles']} B, píxeles: {formatear_tamano(pixeles_len)})"
            )
        else:
            self.lbl_info_archivo.setText(f"Archivo binario ({formatear_tamano(len(datos))})")

        self.caja_archivo.setProperty("cargado", True)
        actualizar_estilo(self.caja_archivo)

        self.pixmap_entrada = cargar_pixmap(ruta)
        self.pixmap_salida = None
        self.pie_entrada.setText(ruta.name)
        self.meta_entrada.setText(
            f"{self.pixmap_entrada.width()} × {self.pixmap_entrada.height()} px"
            if self.pixmap_entrada else formatear_tamano(len(datos))
        )
        self.pie_salida.setText("—")
        self.meta_salida.setText("Sin cargar")
        self.lienzo_salida.setPixmap(QPixmap())
        self.lienzo_salida.setText("Aquí aparecerá la imagen cifrada o descifrada.")
        self.btn_usar_resultado.setEnabled(False)
        self.btn_abrir_carpeta.setEnabled(False)

        self._dibujar_previews()
        self._sincronizar_interfaz()
        self._mostrar_estado(f"Archivo cargado: {ruta.name}")

    def _dibujar_previews(self) -> None:
        for lienzo, pixmap in ((self.lienzo_entrada, self.pixmap_entrada), (self.lienzo_salida, self.pixmap_salida)):
            if pixmap is not None:
                ancho = max(1, lienzo.width() - 32)
                alto = max(1, lienzo.height() - 32)
                escalada = pixmap.scaled(
                    ancho, alto, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                lienzo.setText("")
                lienzo.setPixmap(escalada)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._dibujar_previews()

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        urls = event.mimeData().urls()
        if urls and urls[0].toLocalFile():
            self.cargar_archivo(Path(urls[0].toLocalFile()))

    def _ejecutar_modo_actual(self) -> None:
        try:
            llave, c0 = cifrador.validar_entradas(
                str(self.ruta_entrada) if self.ruta_entrada else "",
                self.algoritmo,
                self.modo,
                self.entrada_k.text(),
                self.entrada_c0.text(),
                self.es_hex,
            )
            res = cifrador.procesar_archivo(
                self.ruta_entrada, self.algoritmo, self.modo, self.operacion, llave, c0
            )
        except Exception as exc:
            self._mostrar_estado(str(exc), "error")
            return

        self._mostrar_resultado(res)
        accion = "cifrado" if self.operacion == "cifrar" else "descifrado"
        extra = (
            f" Cabecera BMP intacta ({res['bytes_cabecera']} B); píxeles procesados: {res['bytes_procesados']:,} B."
            if res["es_bmp"] else ""
        )
        self._mostrar_estado(
            f"Archivo {accion} guardado como {res['ruta_salida'].name} ({res['tiempo_ms']:.1f} ms).{extra}",
            "exito",
        )

    def _ejecutar_todos_los_modos(self) -> None:
        try:
            llave, c0 = cifrador.validar_entradas(
                str(self.ruta_entrada) if self.ruta_entrada else "",
                self.algoritmo,
                "CBC",  # Exigimos tanto K como C0 válidos para generar los 5 modos
                self.entrada_k.text(),
                self.entrada_c0.text(),
                self.es_hex,
            )
            resultados = cifrador.procesar_todos_los_modos(
                self.ruta_entrada, self.algoritmo, "cifrar", llave, c0
            )
        except Exception as exc:
            self._mostrar_estado(str(exc), "error")
            return

        indice = cifrador.MODOS_OPERACION.index(self.modo)
        self._mostrar_resultado(resultados[indice])
        nombres = ", ".join(r["ruta_salida"].name for r in resultados)
        self._mostrar_estado(f"Se generaron los 5 archivos cifrados: {nombres}", "exito")

    def _mostrar_resultado(self, res: dict) -> None:
        self.ruta_salida = res["ruta_salida"]
        self.pixmap_salida = cargar_pixmap(self.ruta_salida)
        self.pie_salida.setText(self.ruta_salida.name)
        self.meta_salida.setText(f"{self.algoritmo}-{self.modo} ({res['tiempo_ms']:.1f} ms)")
        self.btn_usar_resultado.setEnabled(True)
        self.btn_abrir_carpeta.setEnabled(True)
        self._dibujar_previews()

    def _usar_resultado_como_entrada(self) -> None:
        if self.ruta_salida and self.ruta_salida.is_file():
            self.cargar_archivo(self.ruta_salida)
            if self.operacion == "cifrar":
                self.botones_operacion["descifrar"].setChecked(True)
                self._cambiar_operacion("descifrar")

    def _abrir_carpeta(self) -> None:
        objetivo = self.ruta_salida or self.ruta_entrada
        if objetivo and objetivo.exists() and sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", str(objetivo.resolve())])
