"""Генератор брендовых SVG и PNG ассетов «Стихотека» на стандартной библиотеке Python."""

from __future__ import annotations

import math
from pathlib import Path
import struct
from typing import Any
from urllib.parse import urlparse
from xml.sax.saxutils import escape as xml_escape
import zlib

RGB = tuple[int, int, int]

DEFAULT_BURGUNDY: RGB = (0x7A, 0x1F, 0x2B)  # #7A1F2B
DEFAULT_BURGUNDY_DARK: RGB = (0x5A, 0x14, 0x1E)
DEFAULT_PAPER: RGB = (0xFA, 0xF6, 0xEE)  # #FAF6EE
DEFAULT_PAPER_SHADE: RGB = (0xE6, 0xDD, 0xD0)  # #E6DDD0
DEFAULT_GOLD: RGB = (0xB8, 0x86, 0x2D)  # #B8862D
DEFAULT_GOLD_LIGHT: RGB = (0xD6, 0xAB, 0x57)
DEFAULT_INK: RGB = (0x1F, 0x1A, 0x17)  # #1F1A17
DEFAULT_MUTED: RGB = (0x5E, 0x54, 0x4C)  # #5E544C


# Чёткий пиксельный шрифт 5x7 (кириллица + латиница + цифры + знаки) для OG-карточки
_FONT_5X7: dict[str, tuple[str, ...]] = {
    "А": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "Б": ("11111", "10000", "10000", "11110", "10001", "10001", "11110"),
    "В": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "Г": ("11111", "10000", "10000", "10000", "10000", "10000", "10000"),
    "Д": ("00110", "01010", "01010", "01010", "01010", "11111", "10001"),
    "Е": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "Ё": ("01010", "00000", "11111", "10000", "11110", "10000", "11111"),
    "Ж": ("10101", "10101", "01110", "00100", "01110", "10101", "10101"),
    "З": ("01110", "10001", "00001", "00110", "00001", "10001", "01110"),
    "И": ("10001", "10001", "10011", "10101", "11001", "10001", "10001"),
    "Й": ("01010", "00000", "10001", "10011", "10101", "11001", "10001"),
    "К": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "Л": ("00111", "01001", "01001", "01001", "01001", "01001", "10001"),
    "М": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "Н": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "О": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "П": ("11111", "10001", "10001", "10001", "10001", "10001", "10001"),
    "Р": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "С": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "Т": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "У": ("10001", "10001", "10001", "01111", "00001", "10001", "01110"),
    "Ф": ("00100", "01110", "10101", "10101", "01110", "00100", "00100"),
    "Х": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Ц": ("10010", "10010", "10010", "10010", "10010", "11111", "00001"),
    "Ч": ("10001", "10001", "10001", "01111", "00001", "00001", "00001"),
    "Ш": ("10101", "10101", "10101", "10101", "10101", "10101", "11111"),
    "Щ": ("10100", "10100", "10100", "10100", "10100", "11111", "00001"),
    "Ъ": ("11000", "01000", "01000", "01110", "01001", "01001", "01110"),
    "Ы": ("10001", "10001", "10001", "11101", "10011", "10011", "11101"),
    "Ь": ("10000", "10000", "10000", "11110", "10001", "10001", "11110"),
    "Э": ("01110", "10001", "00001", "00111", "00001", "10001", "01110"),
    "Ю": ("10010", "10101", "10101", "11101", "10101", "10101", "10010"),
    "Я": ("01111", "10001", "10001", "01111", "00101", "01001", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("01110", "10001", "00001", "00110", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "•": ("00000", "00000", "00100", "01110", "00100", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _parse_hex_color(value: Any, fallback: RGB) -> RGB:
    if not isinstance(value, str):
        return fallback
    cleaned = value.strip().lstrip("#")
    if len(cleaned) != 6:
        return fallback
    try:
        return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))
    except ValueError:
        return fallback


def _rgb_hex(color: RGB) -> str:
    return f"#{color[0]:02X}{color[1]:02X}{color[2]:02X}"


def _darken(color: RGB, factor: float = 0.75) -> RGB:
    return (
        max(0, min(255, int(color[0] * factor))),
        max(0, min(255, int(color[1] * factor))),
        max(0, min(255, int(color[2] * factor))),
    )


class _Canvas:
    """Лёгкий RGB-буфер для быстрой растеризации PNG без сторонних библиотек."""

    def __init__(self, width: int, height: int, bg: RGB) -> None:
        self.width = width
        self.height = height
        row = bytes(bg) * width
        self.buf = bytearray(row * height)

    def fill_span(self, y: int, x0: int, x1: int, color: RGB) -> None:
        if y < 0 or y >= self.height:
            return
        left = max(0, x0)
        right = min(self.width, x1)
        if left >= right:
            return
        start = (y * self.width + left) * 3
        end = (y * self.width + right) * 3
        self.buf[start:end] = bytes(color) * (right - left)

    def fill_rect(self, x: int, y: int, w: int, h: int, color: RGB) -> None:
        if w <= 0 or h <= 0:
            return
        x0 = max(0, x)
        x1 = min(self.width, x + w)
        if x0 >= x1:
            return
        span = bytes(color) * (x1 - x0)
        y0 = max(0, y)
        y1 = min(self.height, y + h)
        stride = self.width * 3
        for row_y in range(y0, y1):
            start = row_y * stride + x0 * 3
            self.buf[start : start + len(span)] = span

    def stroke_rect(self, x: int, y: int, w: int, h: int, thickness: int, color: RGB) -> None:
        t = max(1, thickness)
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def fill_rounded_rect(self, x: int, y: int, w: int, h: int, radius: int, color: RGB) -> None:
        r = max(0, min(radius, w // 2, h // 2))
        if r == 0:
            self.fill_rect(x, y, w, h, color)
            return
        # Центральная часть без скруглений
        self.fill_rect(x, y + r, w, h - 2 * r, color)
        r_sq = r * r
        for dy in range(r):
            dist_y = r - dy - 0.5
            dx = int(math.ceil(r - math.sqrt(max(0.0, r_sq - dist_y * dist_y))))
            self.fill_span(y + dy, x + dx, x + w - dx, color)
            self.fill_span(y + h - 1 - dy, x + dx, x + w - dx, color)

    def fill_diamond(self, cx: int, cy: int, radius: int, color: RGB) -> None:
        r = max(1, radius)
        for dy in range(-r, r + 1):
            half = r - abs(dy)
            self.fill_span(cy + dy, cx - half, cx + half + 1, color)

    def fill_circle(self, cx: int, cy: int, radius: int, color: RGB) -> None:
        r = max(1, radius)
        r_sq = r * r
        for dy in range(-r, r + 1):
            half = int(math.sqrt(max(0, r_sq - dy * dy)))
            self.fill_span(cy + dy, cx - half, cx + half + 1, color)

    def draw_thick_line(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        radius: int,
        color: RGB,
    ) -> None:
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0)))
        for i in range(steps + 1):
            t = i / steps
            px = int(round(x0 + (x1 - x0) * t))
            py = int(round(y0 + (y1 - y0) * t))
            self.fill_circle(px, py, radius, color)

    def draw_text(
        self,
        x: int,
        y: int,
        text: str,
        scale: int,
        color: RGB,
        letter_spacing: int = 2,
    ) -> int:
        cursor_x = x
        s = max(1, scale)
        step_x = (5 + letter_spacing) * s
        for ch in text.upper():
            glyph = _FONT_5X7.get(ch)
            if glyph is None:
                cursor_x += step_x // 2
                continue
            for row_idx, row_bits in enumerate(glyph):
                for col_idx, bit in enumerate(row_bits):
                    if bit == "1":
                        self.fill_rect(cursor_x + col_idx * s, y + row_idx * s, s, s, color)
            cursor_x += step_x
        return cursor_x

    def to_png_bytes(self) -> bytes:
        def chunk(chunk_type: bytes, data: bytes) -> bytes:
            crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
            return struct.pack(">I4s", len(data), chunk_type) + data + struct.pack(">I", crc)

        ihdr = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        stride = self.width * 3
        raw = bytearray((stride + 1) * self.height)
        for y in range(self.height):
            dst = y * (stride + 1)
            src = y * stride
            raw[dst] = 0
            raw[dst + 1 : dst + 1 + stride] = self.buf[src : src + stride]

        compressed = zlib.compress(bytes(raw), level=6)
        return (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", compressed)
            + chunk(b"IEND", b"")
        )


def _draw_book_and_quill_emblem(
    canvas: _Canvas,
    x: int,
    y: int,
    size: int,
    *,
    burgundy: RGB,
    paper: RGB,
    gold: RGB,
) -> None:
    """Рисует фирменный знак «Стихотеки»: бордовый переплёт, золотая рамка, раскрытая книга и перо."""
    burgundy_dark = _darken(burgundy, 0.76)
    pad = max(2, int(size * 0.08))
    radius = max(4, int(size * 0.16))

    # Основа значка
    canvas.fill_rounded_rect(x, y, size, size, radius, burgundy)

    # Тонкая золотая рамка-экслибрис
    frame_t = max(1, int(size * 0.022))
    canvas.stroke_rect(x + pad, y + pad, size - 2 * pad, size - 2 * pad, frame_t, gold)

    # Угловые ромбы на больших размерах
    if size >= 120:
        d_rad = max(3, int(size * 0.022))
        inset = pad + max(6, int(size * 0.055))
        for cx in (x + inset, x + size - inset):
            for cy in (y + inset, y + size - inset):
                canvas.fill_diamond(cx, cy, d_rad, gold)

    # Золотое перо над раскрытой книгой
    cx = x + size // 2
    quill_top_x = x + int(size * 0.67)
    quill_top_y = y + int(size * 0.18)
    quill_tip_x = x + int(size * 0.49)
    quill_tip_y = y + int(size * 0.49)

    feather_r = max(1, int(size * 0.032))
    # Опахало пера (золотой лист)
    steps = max(8, size // 8)
    for i in range(steps + 1):
        t = i / steps
        # От кончика к вершине пера
        px = quill_tip_x + (quill_top_x - quill_tip_x) * t
        py = quill_tip_y + (quill_top_y - quill_tip_y) * t
        if t > 0.22:
            width_factor = math.sin(math.pi * (t - 0.2) / 0.85)
            rad = max(1, int(size * 0.062 * max(0.2, width_factor)))
            canvas.fill_circle(int(px), int(py - size * 0.015), rad, gold)
    # Стержень пера
    canvas.draw_thick_line(
        quill_tip_x,
        quill_tip_y,
        quill_top_x,
        quill_top_y,
        max(1, feather_r // 2),
        DEFAULT_GOLD_LIGHT,
    )
    # Остриё пера
    canvas.fill_circle(quill_tip_x, quill_tip_y, max(1, int(size * 0.016)), paper)

    # Раскрытая книга (левая и правая страницы с изгибом к корешку)
    book_top = y + int(size * 0.48)
    book_bottom = y + int(size * 0.79)
    book_h = max(8, book_bottom - book_top)
    half_w = int(size * 0.30)
    spine_gap = max(1, int(size * 0.016))

    # Тёмная подложка-переплёт под страницами
    cover_pad = max(2, int(size * 0.028))
    canvas.fill_rounded_rect(
        cx - half_w - cover_pad,
        book_top + cover_pad,
        2 * (half_w + cover_pad),
        book_h + cover_pad,
        max(2, int(size * 0.03)),
        burgundy_dark,
    )
    # Золотой обрез под переплётом
    canvas.fill_rect(
        cx - half_w,
        book_bottom - max(1, int(size * 0.018)),
        2 * half_w,
        max(2, int(size * 0.032)),
        gold,
    )

    # Страницы с плавным подъёмом от корешка
    for col in range(half_w - spine_gap):
        frac = col / max(1, half_w - spine_gap)
        arch = int(round(math.sin(frac * math.pi * 0.72) * size * 0.042))
        col_y = book_top - arch
        # Левая страница
        lx = cx - spine_gap - 1 - col
        canvas.fill_rect(lx, col_y, 1, book_h, paper)
        # Правая страница
        rx = cx + spine_gap + col
        canvas.fill_rect(rx, col_y, 1, book_h, paper)

    # Корешок и закладка
    canvas.fill_rect(cx - spine_gap, book_top, spine_gap * 2, book_h, DEFAULT_PAPER_SHADE)
    ribbon_w = max(2, int(size * 0.032))
    canvas.fill_rect(cx - ribbon_w // 2, book_bottom - max(1, int(size * 0.02)), ribbon_w, max(4, int(size * 0.095)), gold)

    # Стихотворные строки на страницах (на размерах >= 96)
    if size >= 96:
        line_h = max(2, int(size * 0.015))
        line_gap = max(4, int(size * 0.052))
        margin = max(4, int(size * 0.048))
        line_w = max(6, half_w - spine_gap - 2 * margin)
        for idx in range(4):
            ly = book_top + int(size * 0.04) + idx * line_gap
            short_w = int(line_w * (0.78 if idx % 2 == 1 else 0.96))
            # Левая страница
            canvas.fill_rect(cx - half_w + margin, ly, short_w, line_h, DEFAULT_PAPER_SHADE)
            # Правая страница
            canvas.fill_rect(cx + spine_gap + margin, ly, short_w, line_h, DEFAULT_PAPER_SHADE)


def _render_icon_svg(burgundy: RGB, paper: RGB, gold: RGB, brand: str = "Стихотека") -> str:
    b_hex = _rgb_hex(burgundy)
    b_dark = _rgb_hex(_darken(burgundy, 0.76))
    p_hex = _rgb_hex(paper)
    g_hex = _rgb_hex(gold)
    g_light = _rgb_hex(DEFAULT_GOLD_LIGHT)
    shade = _rgb_hex(DEFAULT_PAPER_SHADE)
    safe_brand = xml_escape(brand, {'"': "&quot;", "'": "&apos;"})
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512" role="img" aria-label="{safe_brand}">\n'
        f'  <rect x="0" y="0" width="512" height="512" rx="96" fill="{b_hex}"/>\n'
        f'  <rect x="38" y="38" width="436" height="436" rx="68" fill="none" stroke="{g_hex}" stroke-width="10"/>\n'
        f'  <polygon points="82,70 94,82 82,94 70,82" fill="{g_hex}"/>\n'
        f'  <polygon points="430,70 442,82 430,94 418,82" fill="{g_hex}"/>\n'
        f'  <polygon points="82,418 94,430 82,442 70,430" fill="{g_hex}"/>\n'
        f'  <polygon points="430,418 442,430 430,442 418,430" fill="{g_hex}"/>\n'
        f'  <path d="M252 246 C272 174, 314 118, 366 94 C350 156, 316 206, 262 246 Z" fill="{g_hex}"/>\n'
        f'  <path d="M254 250 L356 106" stroke="{g_light}" stroke-width="7" stroke-linecap="round"/>\n'
        f'  <rect x="92" y="256" width="328" height="166" rx="18" fill="{b_dark}"/>\n'
        f'  <rect x="104" y="396" width="304" height="16" rx="4" fill="{g_hex}"/>\n'
        f'  <path d="M250 258 C210 232, 148 232, 108 250 L108 394 C150 378, 210 380, 250 400 Z" fill="{p_hex}"/>\n'
        f'  <path d="M262 258 C302 232, 364 232, 404 250 L404 394 C362 378, 302 380, 262 400 Z" fill="{p_hex}"/>\n'
        f'  <rect x="250" y="256" width="12" height="144" fill="{shade}"/>\n'
        f'  <polygon points="248,402 264,402 264,446 256,436 248,446" fill="{g_hex}"/>\n'
        f'  <g stroke="{shade}" stroke-width="7" stroke-linecap="round">\n'
        '    <line x1="134" y1="288" x2="226" y2="288"/>\n'
        '    <line x1="134" y1="316" x2="210" y2="316"/>\n'
        '    <line x1="134" y1="344" x2="224" y2="344"/>\n'
        '    <line x1="286" y1="288" x2="378" y2="288"/>\n'
        '    <line x1="286" y1="316" x2="362" y2="316"/>\n'
        '    <line x1="286" y1="344" x2="376" y2="344"/>\n'
        '  </g>\n'
        '</svg>\n'
    )


def _render_icon_png(size: int, burgundy: RGB, paper: RGB, gold: RGB) -> bytes:
    canvas = _Canvas(size, size, burgundy)
    _draw_book_and_quill_emblem(
        canvas,
        0,
        0,
        size,
        burgundy=burgundy,
        paper=paper,
        gold=gold,
    )
    return canvas.to_png_bytes()


def _outside_rounded_corner(x: int, y: int, size: int, radius: int) -> bool:
    r = max(0, min(radius, size // 2))
    if r == 0:
        return False
    if y < r:
        dy = y
    elif y >= size - r:
        dy = size - 1 - y
    else:
        return False
    dist_y = r - dy - 0.5
    dx = int(math.ceil(r - math.sqrt(max(0.0, r * r - dist_y * dist_y))))
    return x < dx or x >= size - dx


def _render_ico_bytes(
    sizes: tuple[int, ...],
    burgundy: RGB,
    paper: RGB,
    gold: RGB,
) -> bytes:
    """Формирует мультиразмерный favicon.ico (32-bit BGRA DIB + AND-маска с прозрачными углами)."""
    dibs: list[tuple[int, bytes]] = []
    for size in sizes:
        canvas = _Canvas(size, size, burgundy)
        _draw_book_and_quill_emblem(
            canvas,
            0,
            0,
            size,
            burgundy=burgundy,
            paper=paper,
            gold=gold,
        )
        radius = max(4, int(size * 0.16))
        xor_data = bytearray(size * size * 4)
        and_row_bytes = ((size + 31) // 32) * 4
        and_data = bytearray(and_row_bytes * size)

        for y in range(size):
            # В BMP/ICO строки хранятся снизу вверх
            dib_row = size - 1 - y
            src_row_offset = y * size * 3
            xor_row_offset = dib_row * size * 4
            and_row_offset = dib_row * and_row_bytes
            for x in range(size):
                src_px = src_row_offset + x * 3
                r_val = canvas.buf[src_px]
                g_val = canvas.buf[src_px + 1]
                b_val = canvas.buf[src_px + 2]
                transparent = _outside_rounded_corner(x, y, size, radius)
                dst_px = xor_row_offset + x * 4
                if transparent:
                    xor_data[dst_px : dst_px + 4] = b"\x00\x00\x00\x00"
                    and_data[and_row_offset + (x >> 3)] |= 1 << (7 - (x & 7))
                else:
                    xor_data[dst_px] = b_val
                    xor_data[dst_px + 1] = g_val
                    xor_data[dst_px + 2] = r_val
                    xor_data[dst_px + 3] = 255

        header = struct.pack(
            "<IIIHHIIIIII",
            40,
            size,
            size * 2,
            1,
            32,
            0,
            len(xor_data) + len(and_data),
            0,
            0,
            0,
            0,
        )
        dibs.append((size, header + bytes(xor_data) + bytes(and_data)))

    parts: list[bytes] = [struct.pack("<HHH", 0, 1, len(dibs))]
    offset = 6 + 16 * len(dibs)
    for size, dib in dibs:
        dim = size if size < 256 else 0
        parts.append(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(dib), offset))
        offset += len(dib)
    for _, dib in dibs:
        parts.append(dib)
    return b"".join(parts)


def generate_favicon_ico(out_ico_path: Path, config: dict[str, Any]) -> Path:
    ico_path = Path(out_ico_path)
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    burgundy = _parse_hex_color(config.get("theme_color"), DEFAULT_BURGUNDY)
    paper = _parse_hex_color(config.get("background_color"), DEFAULT_PAPER)
    ico_path.write_bytes(_render_ico_bytes((16, 32, 48), burgundy, paper, DEFAULT_GOLD))
    return ico_path


def _render_og_image_png(config: dict[str, Any], burgundy: RGB, paper: RGB, gold: RGB) -> bytes:
    width, height = 1200, 630
    canvas = _Canvas(width, height, paper)

    # Бордовая книжная полоса слева и золотая кайма
    canvas.fill_rect(0, 0, 44, height, burgundy)
    canvas.fill_rect(44, 0, 6, height, gold)

    # Классическая двойная экслибрис-рамка
    canvas.stroke_rect(76, 36, width - 112, height - 72, 4, burgundy)
    canvas.stroke_rect(90, 50, width - 140, height - 100, 2, gold)

    # Угловые золотые ромбы
    for cx in (110, width - 70):
        for cy in (70, height - 70):
            canvas.fill_diamond(cx, cy, 8, gold)

    # Фирменный знак слева
    emblem_size = 250
    emblem_x = 138
    emblem_y = (height - emblem_size) // 2
    _draw_book_and_quill_emblem(
        canvas,
        emblem_x,
        emblem_y,
        emblem_size,
        burgundy=burgundy,
        paper=paper,
        gold=gold,
    )

    # Текстовая композиция справа
    text_x = 442
    brand = str(config.get("brand_name") or "Стихотека").strip()
    title_scale = 10 if len(brand) <= 10 else 8
    canvas.draw_text(text_x, 186, brand, scale=title_scale, color=burgundy, letter_spacing=2)

    # Золотой разделитель
    rule_y = 286
    canvas.fill_rect(text_x, rule_y, 620, 4, gold)
    canvas.fill_diamond(text_x + 310, rule_y + 2, 10, gold)

    # Подзаголовки
    canvas.draw_text(
        text_x,
        326,
        "РУССКАЯ КЛАССИЧЕСКАЯ ПОЭЗИЯ",
        scale=3,
        color=DEFAULT_INK,
        letter_spacing=1,
    )
    canvas.draw_text(
        text_x,
        374,
        "СТИХИ • РАЗБОРЫ • ТРЕНАЖЁР",
        scale=3,
        color=DEFAULT_MUTED,
        letter_spacing=1,
    )

    # Нижняя строка с доменом из site.json
    parsed = urlparse(str(config.get("site_url") or "https://stihoteka.example"))
    host = (parsed.netloc or "stihoteka.example").upper()
    canvas.draw_text(text_x, 466, host, scale=3, color=gold, letter_spacing=2)

    return canvas.to_png_bytes()


def generate_brand_assets(out_assets_dir: Path, config: dict[str, Any]) -> list[Path]:
    out_dir = Path(out_assets_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    burgundy = _parse_hex_color(config.get("theme_color"), DEFAULT_BURGUNDY)
    paper = _parse_hex_color(config.get("background_color"), DEFAULT_PAPER)
    gold = DEFAULT_GOLD

    created: list[Path] = []

    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    svg_path = out_dir / "icon.svg"
    svg_path.write_text(_render_icon_svg(burgundy, paper, gold, brand=brand), encoding="utf-8")
    created.append(svg_path)

    for filename, size in (
        ("favicon-32.png", 32),
        ("favicon-48.png", 48),
        ("favicon-120.png", 120),
        ("icon-192.png", 192),
        ("icon-512.png", 512),
    ):
        png_path = out_dir / filename
        png_path.write_bytes(_render_icon_png(size, burgundy, paper, gold))
        created.append(png_path)

    og_path = out_dir / "og-image.png"
    og_path.write_bytes(_render_og_image_png(config, burgundy, paper, gold))
    created.append(og_path)

    return created
