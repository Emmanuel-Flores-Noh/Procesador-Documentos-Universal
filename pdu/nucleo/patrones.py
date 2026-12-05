"""Expresiones regulares y utilidades de referencias compartidas entre etapas."""
from __future__ import annotations

import re

# Extensiones de los diagramas fuente que pdu compila (Mermaid y draw.io).
EXTENSIONES_DIAGRAMA = (".mmd", ".drawio")

# ![alt](ruta.mmd)  -> referencia a un diagrama Mermaid.
PATRON_MMD = re.compile(r"!\[([^\]]*)\]\(([^)]+)\.mmd\)")
# ![alt](ruta.mmd) o ![alt](ruta.drawio)  -> cualquier diagrama compilable.
# Grupos: 1 = alt, 2 = ruta sin extensión, 3 = extensión sin punto.
# `x.drawio.svg` / `x.drawio.png` no coinciden: son imágenes normales.
PATRON_DIAGRAMA = re.compile(r"!\[([^\]]*)\]\(([^)]+)\.(mmd|drawio)\)")
# ![alt](destino "titulo opcional")  -> imagen Markdown genérica.
PATRON_IMG = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
# <img ... src="...">  -> imagen HTML embebida en el Markdown.
PATRON_HTML_IMG = re.compile(r'(<img\b[^>]*?\bsrc=["\'])([^"\']+)(["\'][^>]*?>)', re.IGNORECASE)

_PATRON_URL_EXTERNA = re.compile(r"^(https?://|data:|file://)", re.IGNORECASE)


def es_url_externa(ruta: str) -> bool:
    """Indica si `ruta` es una URL (http, data o file) que no debe reescribirse."""
    return bool(_PATRON_URL_EXTERNA.match(ruta))
