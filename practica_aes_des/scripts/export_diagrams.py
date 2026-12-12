"""Genera diagramas vectoriales de alta resolución (.png) para los modos de operación.

Exporta imágenes listas para reportes y presentaciones en la carpeta ``diagramas/``:
- ECB (cifrado y descifrado)
- CBC (cifrado, descifrado y propagación de error por bloque alterado)
- CFB (cifrado y descifrado)
- OFB (cifrado y descifrado)
- CTR (cifrado y descifrado)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QApplication

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from estilos import COLORES, fuente_mono, fuente_ui

PALETTE = {
    "ink": COLORES["texto"],
    "ink_secondary": COLORES["texto_sec"],
    "ink_muted": COLORES["texto_tenue"],
    "surface_alt": COLORES["suave"],
    "border_strong": COLORES["borde_fuerte"],
    "cobalt": COLORES["azul"],
    "cobalt_soft": COLORES["azul_suave"],
    "emerald": COLORES["verde"],
    "emerald_soft": COLORES["verde_suave"],
    "crimson": COLORES["rojo"],
    "crimson_soft": COLORES["rojo_suave"],
    "amber": "#B45309",
    "amber_soft": "#FEF7E6",
}

MODOS = ("ECB", "CBC", "CFB", "OFB", "CTR")
OPERACIONES = ("cifrar", "descifrar")

# Lienzo lógico 960x420 escalado a 2x (1920x840 px) para nitidez de impresión/presentación.
LOGICAL_W = 960
LOGICAL_H = 420
SCALE = 2


class DiagramRenderer:
    """Dibuja diagramas limpios de modos de operación de cifradores por bloques."""

    def __init__(self) -> None:
        self.ui_font = fuente_ui()
        self.mono_font = fuente_mono()

    def render_mode(
        self,
        mode: str,
        operation: str,
        output_path: Path,
        highlight_error: bool = False,
    ) -> None:
        image = QImage(LOGICAL_W * SCALE, LOGICAL_H * SCALE, QImage.Format.Format_ARGB32)
        image.setDevicePixelRatio(SCALE)
        image.fill(QColor("#FFFFFF"))

        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # Marco sutil de lámina técnica
        painter.setPen(QPen(QColor("#D4DCE5"), 1.0))
        painter.drawRoundedRect(QRectF(12, 12, LOGICAL_W - 24, LOGICAL_H - 24), 8, 8)

        if highlight_error:
            title = "Modo CBC — Descifrado con bloque cifrado alterado (propagación de error)"
            subtitle = "Un cambio en el bloque C1 corrompe por completo a P1 y altera los mismos bits en P2; desde P3 el descifrado se recupera."
        else:
            op_label = "Cifrado" if operation == "cifrar" else "Descifrado"
            title = f"Modo de operación {mode} — {op_label}"
            subtitle = self._subtitle_for(mode, operation)

        self._draw_header(painter, title, subtitle)

        cx1 = LOGICAL_W * 0.27
        cx2 = LOGICAL_W * 0.56
        cx3 = LOGICAL_W * 0.84

        if highlight_error:
            self._draw_cbc_error_propagation(painter, cx1, cx2, cx3)
        elif mode == "ECB":
            self._draw_ecb(painter, operation, cx1, cx2, cx3)
        elif mode == "CBC":
            self._draw_cbc(painter, operation, cx1, cx2, cx3)
        elif mode == "CFB":
            self._draw_cfb(painter, operation, cx1, cx2, cx3)
        elif mode == "OFB":
            self._draw_ofb(painter, operation, cx1, cx2, cx3)
        elif mode == "CTR":
            self._draw_ctr(painter, operation, cx1, cx2, cx3)

        painter.end()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(str(output_path), "PNG")

    def _subtitle_for(self, mode: str, operation: str) -> str:
        is_enc = operation == "cifrar"
        mapping = {
            ("ECB", True): "C_i = E_K(P_i). Cada bloque se cifra de forma independiente sin vector de inicialización (C0).",
            ("ECB", False): "P_i = D_K(C_i). Cada bloque cifrado se descifra de forma independiente con la llave K.",
            ("CBC", True): "C_i = E_K(P_i ⊕ C_{i-1}). El vector C0 inicia el encadenamiento para ocultar patrones repetitivos.",
            ("CBC", False): "P_i = D_K(C_i) ⊕ C_{i-1}. Cada bloque descifrado se combina mediante XOR con el bloque cifrado anterior.",
            ("CFB", True): "C_i = P_i ⊕ E_K(C_{i-1}). Se emplea la función de cifrado E_K realimentando el bloque cifrado anterior.",
            ("CFB", False): "P_i = C_i ⊕ E_K(C_{i-1}). Incluso al descifrar se utiliza E_K con el bloque cifrado anterior.",
            ("OFB", True): "O_i = E_K(O_{i-1}), C_i = P_i ⊕ O_i (con O_0 = C0). El flujo de salida es independiente del texto plano.",
            ("OFB", False): "O_i = E_K(O_{i-1}), P_i = C_i ⊕ O_i (con O_0 = C0). Operación simétrica: cifrar dos veces recupera la entrada.",
            ("CTR", True): "C_i = P_i ⊕ E_K(C0 + i - 1). Cifra valores consecutivos del contador; admite paralelismo total.",
            ("CTR", False): "P_i = C_i ⊕ E_K(C0 + i - 1). Utiliza la misma función E_K sobre el contador inicializado en C0.",
        }
        return mapping[(mode, is_enc)]

    def _draw_header(self, painter: QPainter, title: str, subtitle: str) -> None:
        painter.save()
        title_font = QFont(self.ui_font, 15)
        title_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(title_font)
        painter.setPen(QColor(PALETTE["ink"]))
        painter.drawText(QRectF(32, 26, LOGICAL_W - 64, 28), Qt.AlignmentFlag.AlignLeft, title)

        sub_font = QFont(self.ui_font, 10)
        painter.setFont(sub_font)
        painter.setPen(QColor(PALETTE["ink_secondary"]))
        painter.drawText(QRectF(32, 56, LOGICAL_W - 64, 24), Qt.AlignmentFlag.AlignLeft, subtitle)

        painter.setPen(QPen(QColor("#E2E8F0"), 1.0))
        painter.drawLine(QPointF(32, 86), QPointF(LOGICAL_W - 32, 86))
        painter.restore()

    def _draw_footer_legend(self, painter: QPainter, text: str) -> None:
        painter.save()
        font = QFont(self.ui_font, 9)
        painter.setFont(font)
        painter.setPen(QColor(PALETTE["ink_muted"]))
        painter.drawText(
            QRectF(32, LOGICAL_H - 42, LOGICAL_W - 64, 22),
            Qt.AlignmentFlag.AlignCenter,
            text,
        )
        painter.restore()

    def _draw_box(
        self,
        painter: QPainter,
        cx: float,
        cy: float,
        bw: float,
        bh: float,
        text: str,
        style: str = "neutral",
    ) -> None:
        rect = QRectF(cx - bw / 2, cy - bh / 2, bw, bh)
        path = QPainterPath()
        path.addRoundedRect(rect, 6, 6)

        styles = {
            "neutral": (PALETTE["surface_alt"], PALETTE["border_strong"], PALETTE["ink"]),
            "cipher": (PALETTE["cobalt_soft"], PALETTE["cobalt"], PALETTE["cobalt"]),
            "iv": (PALETTE["emerald_soft"], PALETTE["emerald"], PALETTE["emerald"]),
            "error": (PALETTE["crimson_soft"], PALETTE["crimson"], PALETTE["crimson"]),
            "warn": (PALETTE["amber_soft"], PALETTE["amber"], PALETTE["amber"]),
        }
        fill_hex, border_hex, text_hex = styles[style]

        painter.save()
        painter.fillPath(path, QColor(fill_hex))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(border_hex), 1.6))
        painter.drawPath(path)

        font = QFont(self.mono_font, 11)
        font.setWeight(QFont.Weight.DemiBold if style != "neutral" else QFont.Weight.Medium)
        painter.setFont(font)
        painter.setPen(QColor(text_hex))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()

    def _draw_key_tag(self, painter: QPainter, cx: float, cy: float, bw: float) -> None:
        """Dibuja la flecha de entrada de la llave K al costado izquierdo del bloque E_K / D_K."""
        kx = cx - bw / 2 - 44
        self._draw_box(painter, kx, cy, 32, 26, "K", style="neutral")
        self._draw_arrow(painter, [(kx + 16, cy), (cx - bw / 2, cy)], color_hex=PALETTE["ink_muted"])

    def _draw_xor(self, painter: QPainter, cx: float, cy: float, radius: float = 15.0) -> None:
        painter.save()
        painter.setBrush(QColor("#FFFFFF"))
        painter.setPen(QPen(QColor(PALETTE["ink"]), 1.7))
        painter.drawEllipse(QPointF(cx, cy), radius, radius)
        inner = radius * 0.65
        painter.drawLine(QPointF(cx - inner, cy), QPointF(cx + inner, cy))
        painter.drawLine(QPointF(cx, cy - inner), QPointF(cx, cy + inner))
        painter.restore()

    def _draw_arrow(
        self,
        painter: QPainter,
        points: list[tuple[float, float]],
        color_hex: str | None = None,
    ) -> None:
        if len(points) < 2:
            return
        painter.save()
        color = QColor(color_hex or PALETTE["ink_secondary"])
        painter.setPen(QPen(color, 1.7))
        for i in range(len(points) - 1):
            painter.drawLine(QPointF(*points[i]), QPointF(*points[i + 1]))

        x1, y1 = points[-2]
        x2, y2 = points[-1]
        dx, dy = x2 - x1, y2 - y1
        length = (dx * dx + dy * dy) ** 0.5
        if length > 1e-4:
            ux, uy = dx / length, dy / length
            size = 8.0
            left = QPointF(x2 - ux * size - uy * (size * 0.45), y2 - uy * size + ux * (size * 0.45))
            right = QPointF(x2 - ux * size + uy * (size * 0.45), y2 - uy * size - ux * (size * 0.45))
            painter.setBrush(color)
            painter.drawPolygon(QPolygonF([QPointF(x2, y2), left, right]))
        painter.restore()

    # ------------------------------------------------------------------
    # Topologías de cada modo (3 bloques consecutivos)
    # ------------------------------------------------------------------

    def _draw_ecb(self, painter: QPainter, operation: str, cx1: float, cx2: float, cx3: float) -> None:
        is_enc = operation == "cifrar"
        in_lbls = ("P1", "P2", "P3") if is_enc else ("C1", "C2", "C3")
        out_lbls = ("C1", "C2", "C3") if is_enc else ("P1", "P2", "P3")
        fn = "E_K" if is_enc else "D_K"

        y_top, y_mid, y_bot = 136.0, 232.0, 328.0
        for cx, t, b in zip((cx1, cx2, cx3), in_lbls, out_lbls):
            self._draw_box(painter, cx, y_top, 68, 32, t)
            self._draw_box(painter, cx, y_mid, 108, 44, fn, style="cipher")
            self._draw_key_tag(painter, cx, y_mid, 108)
            self._draw_box(painter, cx, y_bot, 68, 32, b)
            self._draw_arrow(painter, [(cx, y_top + 16), (cx, y_mid - 22)])
            self._draw_arrow(painter, [(cx, y_mid + 22), (cx, y_bot - 16)])

        self._draw_footer_legend(
            painter,
            "K: llave secreta (DES = 8 B, AES = 16 B)   |   P_i: bloque de texto plano   |   C_i: bloque cifrado",
        )

    def _draw_cbc(self, painter: QPainter, operation: str, cx1: float, cx2: float, cx3: float) -> None:
        is_enc = operation == "cifrar"
        centers = (cx1, cx2, cx3)
        if is_enc:
            y_in, y_xor, y_enc, y_out = 122.0, 182.0, 256.0, 336.0
            self._draw_box(painter, cx1 - 120, y_xor, 64, 32, "C0", style="iv")
            self._draw_arrow(painter, [(cx1 - 88, y_xor), (cx1 - 15, y_xor)], PALETTE["emerald"])

            for idx, cx in enumerate(centers, start=1):
                self._draw_box(painter, cx, y_in, 64, 30, f"P{idx}")
                self._draw_xor(painter, cx, y_xor)
                self._draw_box(painter, cx, y_enc, 104, 42, "E_K", style="cipher")
                self._draw_key_tag(painter, cx, y_enc, 104)
                self._draw_box(painter, cx, y_out, 64, 30, f"C{idx}")
                self._draw_arrow(painter, [(cx, y_in + 15), (cx, y_xor - 15)])
                self._draw_arrow(painter, [(cx, y_xor + 15), (cx, y_enc - 21)])
                self._draw_arrow(painter, [(cx, y_enc + 21), (cx, y_out - 15)])

            for src_cx, dst_cx in ((cx1, cx2), (cx2, cx3)):
                mid_x = (src_cx + dst_cx) / 2 - 14
                self._draw_arrow(
                    painter,
                    [(src_cx, y_enc + 36), (mid_x, y_enc + 36), (mid_x, y_xor), (dst_cx - 15, y_xor)],
                    PALETTE["cobalt"],
                )
        else:
            y_in, y_dec, y_xor, y_out = 122.0, 200.0, 278.0, 340.0
            self._draw_box(painter, cx1 - 120, y_xor, 64, 32, "C0", style="iv")
            self._draw_arrow(painter, [(cx1 - 88, y_xor), (cx1 - 15, y_xor)], PALETTE["emerald"])

            for idx, cx in enumerate(centers, start=1):
                self._draw_box(painter, cx, y_in, 64, 30, f"C{idx}")
                self._draw_box(painter, cx, y_dec, 104, 42, "D_K", style="cipher")
                self._draw_key_tag(painter, cx, y_dec, 104)
                self._draw_xor(painter, cx, y_xor)
                self._draw_box(painter, cx, y_out, 64, 30, f"P{idx}")
                self._draw_arrow(painter, [(cx, y_in + 15), (cx, y_dec - 21)])
                self._draw_arrow(painter, [(cx, y_dec + 21), (cx, y_xor - 15)])
                self._draw_arrow(painter, [(cx, y_xor + 15), (cx, y_out - 15)])

            for src_cx, dst_cx in ((cx1, cx2), (cx2, cx3)):
                mid_x = (src_cx + dst_cx) / 2 - 14
                self._draw_arrow(
                    painter,
                    [(src_cx, y_in + 28), (mid_x, y_in + 28), (mid_x, y_xor), (dst_cx - 15, y_xor)],
                    PALETTE["cobalt"],
                )

        self._draw_footer_legend(
            painter,
            "C0: vector de inicialización (DES = 8 B, AES = 16 B)   |   ⊕: operación XOR bit a bit",
        )

    def _draw_cbc_error_propagation(self, painter: QPainter, cx1: float, cx2: float, cx3: float) -> None:
        """Diagrama específico para fundamentar el experimento del círculo morado en CBC."""
        y_in, y_dec, y_xor, y_out = 122.0, 200.0, 278.0, 340.0
        self._draw_box(painter, cx1 - 120, y_xor, 64, 32, "C0", style="iv")
        self._draw_arrow(painter, [(cx1 - 88, y_xor), (cx1 - 15, y_xor)], PALETTE["emerald"])

        blocks = [
            (cx1, "C1*", "error", "P1* (ruido)", "error"),
            (cx2, "C2", "neutral", "P2* (bit a bit)", "warn"),
            (cx3, "C3", "neutral", "P3 (intacto)", "iv"),
        ]
        for cx, c_lbl, c_style, p_lbl, p_style in blocks:
            self._draw_box(painter, cx, y_in, 76, 30, c_lbl, style=c_style)
            self._draw_box(painter, cx, y_dec, 102, 42, "D_K", style="error" if c_style == "error" else "cipher")
            self._draw_key_tag(painter, cx, y_dec, 102)
            self._draw_xor(painter, cx, y_xor)
            self._draw_box(painter, cx, y_out, 134, 30, p_lbl, style=p_style)
            self._draw_arrow(
                painter,
                [(cx, y_in + 15), (cx, y_dec - 21)],
                PALETTE["crimson"] if c_style == "error" else None,
            )
            self._draw_arrow(
                painter,
                [(cx, y_dec + 21), (cx, y_xor - 15)],
                PALETTE["crimson"] if c_style == "error" else None,
            )
            self._draw_arrow(
                painter,
                [(cx, y_xor + 15), (cx, y_out - 15)],
                PALETTE["crimson"] if p_style == "error" else (PALETTE["amber"] if p_style == "warn" else PALETTE["emerald"]),
            )

        # C1* alterado entra al XOR de P2 (propagación de error en rojo)
        mid1 = (cx1 + cx2) / 2 - 14
        self._draw_arrow(
            painter,
            [(cx1, y_in + 28), (mid1, y_in + 28), (mid1, y_xor), (cx2 - 15, y_xor)],
            PALETTE["crimson"],
        )
        # C2 intacto entra al XOR de P3 (recuperación)
        mid2 = (cx2 + cx3) / 2 - 14
        self._draw_arrow(
            painter,
            [(cx2, y_in + 28), (mid2, y_in + 28), (mid2, y_xor), (cx3 - 15, y_xor)],
            PALETTE["emerald"],
        )

        self._draw_footer_legend(
            painter,
            "C1* alterado (círculo morado): D_K(C1*) genera ruido total en P1* y C1* altera exactamente los mismos bits al hacer XOR en P2*.",
        )

    def _draw_cfb(self, painter: QPainter, operation: str, cx1: float, cx2: float, cx3: float) -> None:
        is_enc = operation == "cifrar"
        in_lbls = ("P1", "P2", "P3") if is_enc else ("C1", "C2", "C3")
        out_lbls = ("C1", "C2", "C3") if is_enc else ("P1", "P2", "P3")

        y_top, y_enc, y_xor, y_out = 118.0, 194.0, 274.0, 340.0
        self._draw_box(painter, cx1, y_top, 64, 30, "C0", style="iv")
        self._draw_arrow(painter, [(cx1, y_top + 15), (cx1, y_enc - 21)], PALETTE["emerald"])

        centers = (cx1, cx2, cx3)
        for cx, in_lbl, out_lbl in zip(centers, in_lbls, out_lbls):
            self._draw_box(painter, cx, y_enc, 100, 42, "E_K", style="cipher")
            self._draw_key_tag(painter, cx, y_enc, 100)
            self._draw_xor(painter, cx, y_xor)
            self._draw_box(painter, cx - 96, y_xor, 52, 30, in_lbl)
            self._draw_box(painter, cx, y_out, 64, 30, out_lbl)
            self._draw_arrow(painter, [(cx - 70, y_xor), (cx - 15, y_xor)])
            self._draw_arrow(painter, [(cx, y_enc + 21), (cx, y_xor - 15)])
            self._draw_arrow(painter, [(cx, y_xor + 15), (cx, y_out - 15)])

        for src_cx, dst_cx in ((cx1, cx2), (cx2, cx3)):
            mid_x = (src_cx + dst_cx) / 2 - 22
            if is_enc:
                self._draw_arrow(
                    painter,
                    [(src_cx, y_xor + 28), (mid_x, y_xor + 28), (mid_x, y_top), (dst_cx, y_top), (dst_cx, y_enc - 21)],
                    PALETTE["cobalt"],
                )
            else:
                tap_x = src_cx - 42
                self._draw_arrow(
                    painter,
                    [(tap_x, y_xor), (tap_x, y_xor + 33), (mid_x, y_xor + 33), (mid_x, y_top), (dst_cx, y_top), (dst_cx, y_enc - 21)],
                    PALETTE["cobalt"],
                )

        self._draw_footer_legend(
            painter,
            "CFB convierte el cifrador por bloques en un cifrador de flujo auto-sincronizable; utiliza E_K en ambos sentidos.",
        )

    def _draw_ofb(self, painter: QPainter, operation: str, cx1: float, cx2: float, cx3: float) -> None:
        is_enc = operation == "cifrar"
        in_lbls = ("P1", "P2", "P3") if is_enc else ("C1", "C2", "C3")
        out_lbls = ("C1", "C2", "C3") if is_enc else ("P1", "P2", "P3")

        y_top, y_enc, y_xor, y_out = 118.0, 194.0, 274.0, 340.0
        self._draw_box(painter, cx1, y_top, 64, 30, "C0", style="iv")
        self._draw_arrow(painter, [(cx1, y_top + 15), (cx1, y_enc - 21)], PALETTE["emerald"])

        centers = (cx1, cx2, cx3)
        for cx, in_lbl, out_lbl in zip(centers, in_lbls, out_lbls):
            self._draw_box(painter, cx, y_enc, 100, 42, "E_K", style="cipher")
            self._draw_key_tag(painter, cx, y_enc, 100)
            self._draw_xor(painter, cx, y_xor)
            self._draw_box(painter, cx - 96, y_xor, 52, 30, in_lbl)
            self._draw_box(painter, cx, y_out, 64, 30, out_lbl)
            self._draw_arrow(painter, [(cx - 70, y_xor), (cx - 15, y_xor)])
            self._draw_arrow(painter, [(cx, y_enc + 21), (cx, y_xor - 15)])
            self._draw_arrow(painter, [(cx, y_xor + 15), (cx, y_out - 15)])

        for src_cx, dst_cx in ((cx1, cx2), (cx2, cx3)):
            mid_x = (src_cx + dst_cx) / 2 - 22
            self._draw_arrow(
                painter,
                [(src_cx, y_enc + 36), (mid_x, y_enc + 36), (mid_x, y_top), (dst_cx, y_top), (dst_cx, y_enc - 21)],
                PALETTE["cobalt"],
            )

        self._draw_footer_legend(
            painter,
            "OFB realimenta la salida O_i de E_K antes de la XOR; no propaga errores y cifrar dos veces devuelve la imagen original.",
        )

    def _draw_ctr(self, painter: QPainter, operation: str, cx1: float, cx2: float, cx3: float) -> None:
        is_enc = operation == "cifrar"
        in_lbls = ("P1", "P2", "P3") if is_enc else ("C1", "C2", "C3")
        out_lbls = ("C1", "C2", "C3") if is_enc else ("P1", "P2", "P3")

        y_top, y_enc, y_xor, y_out = 118.0, 194.0, 274.0, 340.0
        centers = (cx1, cx2, cx3)
        counters = ("C0", "C0 + 1", "C0 + 2")

        for cx, ctr_lbl, in_lbl, out_lbl in zip(centers, counters, in_lbls, out_lbls):
            self._draw_box(painter, cx, y_top, 78, 30, ctr_lbl, style="iv")
            self._draw_box(painter, cx, y_enc, 100, 42, "E_K", style="cipher")
            self._draw_key_tag(painter, cx, y_enc, 100)
            self._draw_xor(painter, cx, y_xor)
            self._draw_box(painter, cx - 96, y_xor, 52, 30, in_lbl)
            self._draw_box(painter, cx, y_out, 64, 30, out_lbl)
            self._draw_arrow(painter, [(cx, y_top + 15), (cx, y_enc - 21)], PALETTE["emerald"])
            self._draw_arrow(painter, [(cx - 70, y_xor), (cx - 15, y_xor)])
            self._draw_arrow(painter, [(cx, y_enc + 21), (cx, y_xor - 15)])
            self._draw_arrow(painter, [(cx, y_xor + 15), (cx, y_out - 15)])

        self._draw_footer_legend(
            painter,
            "CTR permite acceso aleatorio y cifrado/descifrado en paralelo sin propagación de errores entre bloques.",
        )


def export_all_diagrams(output_dir: Path | None = None) -> list[Path]:
    """Exporta todos los diagramas en alta resolución y devuelve sus rutas."""
    target_dir = output_dir or (ROOT_DIR / "diagramas")
    app = QApplication.instance() or QApplication(sys.argv)
    _ = app

    renderer = DiagramRenderer()
    exported: list[Path] = []

    for mode in MODOS:
        for operation in OPERACIONES:
            suffix = "cifrado" if operation == "cifrar" else "descifrado"
            out_file = target_dir / f"{mode.lower()}_{suffix}.png"
            renderer.render_mode(mode, operation, out_file)
            exported.append(out_file)

    error_file = target_dir / "cbc_propagacion_error.png"
    renderer.render_mode("CBC", "descifrar", error_file, highlight_error=True)
    exported.append(error_file)
    return exported


if __name__ == "__main__":
    files = export_all_diagrams()
    print(f"Se exportaron {len(files)} diagramas en {files[0].parent}:")
    for path in files:
        print(f" - {path.name}")
