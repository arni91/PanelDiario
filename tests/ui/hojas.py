"""Lectura sencilla de las hojas de estilo (panel.css, pill.css, ajustes.css) para los tests de diseño."""

from __future__ import annotations

import re

from tests.ui.pintores import UI

TEMA = (UI / "common" / "tema.css").read_text(encoding="utf-8")
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
COLOR_SUELTO = re.compile(r"\b(?:rgba?|hsla?|light-dark)\(")


def sin_comentarios(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def reglas(css: str) -> list[tuple[str, str]]:
    """(selector, declaraciones) de cada regla, sin comentarios ni @keyframes."""
    css = sin_comentarios(css)
    css = re.sub(r"@keyframes[^{]*\{(?:[^{}]*\{[^}]*\})*[^}]*\}", "", css)
    return [(s.strip(), d) for s, d in re.findall(r"([^{}]+)\{([^}]*)\}", css)]


def declaraciones(css: str, propiedad: str) -> list[tuple[str, str]]:
    """(selector, valor) de cada declaración de esa propiedad."""
    return [
        (sel, m.group(1).strip())
        for sel, cuerpo in reglas(css)
        for m in re.finditer(rf"(?:^|;)\s*{propiedad}\s*:\s*([^;]+)", cuerpo)
    ]


def regla(css: str, selector: str) -> str:
    """Las declaraciones de todas las reglas con ese selector exacto (en una lista de selectores o sola)."""
    return ";".join(c for s, c in reglas(css) if selector in [x.strip() for x in s.split(",")])


def tokens_usados(css: str) -> set[str]:
    return set(re.findall(r"var\((--[\w-]+)", css))


def tokens_definidos() -> set[str]:
    return set(re.findall(r"(--[\w-]+)\s*:", TEMA))


def tokens_px(selector: str) -> dict[str, float]:
    """Los tamaños de texto (--t-*) en px de un bloque de tema.css."""
    bloque = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", TEMA)
    assert bloque, selector
    return {k: float(v) for k, v in re.findall(r"(--t-[\w-]+):\s*([\d.]+)px", bloque.group(1))}


def tamanos_de_texto(densidad: str) -> dict[str, float]:
    tokens = tokens_px(":root")
    if densidad == "compacta":
        tokens |= tokens_px(':root[data-densidad="compacta"]')
    return tokens


def px(valor: str, tokens: dict[str, float]) -> float:
    """Tamaño en px de un font-size: var(--t-*), calc(var(--t-*) * k) o N px."""
    if m := re.fullmatch(r"var\((--t-[\w-]+)\)", valor):
        return tokens[m.group(1)]
    if m := re.fullmatch(r"calc\(var\((--t-[\w-]+)\) \* ([\d.]+)\)", valor):
        return tokens[m.group(1)] * float(m.group(2))
    if m := re.fullmatch(r"([\d.]+)px", valor):
        return float(m.group(1))
    raise AssertionError(f"tamaño de texto sin token: {valor}")
