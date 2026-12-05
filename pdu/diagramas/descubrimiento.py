"""Descubrimiento y resolución de diagramas (Mermaid .mmd y draw.io .drawio)."""
from __future__ import annotations

import glob
import os

from ..nucleo.bloques_codigo import proteger
from ..nucleo.contextos import Diagrama
from ..nucleo.patrones import EXTENSIONES_DIAGRAMA, PATRON_DIAGRAMA, PATRON_MMD, es_url_externa
from ..nucleo.rutas import salida_diagramas

__all__ = [
    "PATRON_DIAGRAMA",
    "PATRON_MMD",
    "archivos_diagrama_de_entrada",
    "archivos_mmd_de_entrada",
    "buscar_archivos_diagrama",
    "buscar_archivos_mmd",
    "crear_diagrama",
    "detectar_diagramas",
    "detectar_diagramas_mermaid",
    "esta_actualizado",
    "obtener_salida_diagramas",
    "resolver_ruta_diagrama",
]


def buscar_archivos_diagrama(dir_diagramas: str) -> list[str]:
    """Diagramas fuente (.mmd y .drawio) de una carpeta, ordenados por nombre."""
    return sorted(
        os.path.join(dir_diagramas, nombre)
        for nombre in os.listdir(dir_diagramas) if nombre.lower().endswith(EXTENSIONES_DIAGRAMA)
    ) if os.path.isdir(dir_diagramas) else []


def buscar_archivos_mmd(dir_diagramas: str) -> list[str]:
    return sorted(glob.glob(os.path.join(dir_diagramas, "*.mmd")))


def archivos_diagrama_de_entrada(entrada: str) -> list[str]:
    """Diagramas (.mmd y .drawio) de una entrada de la CLI.

    Acepta un archivo de diagrama, una carpeta con diagramas o una carpeta de
    documentos que contenga `diagramas/`.
    """
    if os.path.isfile(entrada):
        return [os.path.abspath(entrada)]
    archivos = buscar_archivos_diagrama(entrada)
    if not archivos and os.path.isdir(os.path.join(entrada, "diagramas")):
        archivos = buscar_archivos_diagrama(os.path.join(entrada, "diagramas"))
    return archivos


# Compatibilidad: el nombre antiguo ya acepta también .drawio.
archivos_mmd_de_entrada = archivos_diagrama_de_entrada


def detectar_diagramas(archivos_md: list[str]) -> list[str]:
    """Referencias ``![...](x.mmd)`` y ``![...](x.drawio)``, sin duplicados y fuera de bloques de código.

    Cada referencia conserva su extensión (``"flujo.mmd"``, ``"red.drawio"``).
    """
    referencias: list[str] = []
    for archivo in archivos_md:
        with open(archivo, encoding="utf-8") as f:
            texto = proteger(f.read(), prefijo="CODE_BLOCK_IMG").texto
        for match in PATRON_DIAGRAMA.finditer(texto):
            ruta = match.group(2).strip()
            referencia = f"{ruta}.{match.group(3)}"
            if ruta and not es_url_externa(ruta) and referencia not in referencias:
                referencias.append(referencia)
    return referencias


# Compatibilidad: el nombre antiguo detecta ahora ambos tipos.
detectar_diagramas_mermaid = detectar_diagramas


def resolver_ruta_diagrama(referencia: str, docs_dir: str, subcarpeta: str) -> str | None:
    """Busca el diagrama de una referencia en `docs/diagramas`, la subcarpeta del documento y `docs/`.

    La extensión de la referencia (.mmd o .drawio) decide qué archivo se busca;
    sin extensión se asume Mermaid (.mmd).
    """
    referencia = referencia.strip()
    if es_url_externa(referencia):
        return None
    if referencia.startswith("<") and referencia.endswith(">"):
        referencia = referencia[1:-1].strip()
    extension = ".mmd"
    for candidata in EXTENSIONES_DIAGRAMA:
        if referencia.lower().endswith(candidata):
            extension = candidata
            referencia = referencia[: -len(candidata)]
            break
    referencia = referencia.replace("\\", os.sep)

    if os.path.isabs(referencia):
        candidatos = [referencia]
    else:
        candidatos = [
            os.path.join(docs_dir, "diagramas", referencia),
            os.path.join(subcarpeta, referencia),
            os.path.join(docs_dir, referencia),
            os.path.join(docs_dir, "diagramas", os.path.basename(referencia)),
        ]
    for candidato in candidatos:
        candidato = os.path.abspath(candidato + extension)
        if os.path.isfile(candidato):
            return candidato
    return None


def esta_actualizado(ruta_origen: str, *salidas: str) -> bool:
    """True si todas las `salidas` (PNG, PDF, SVG...) existen y son más recientes que el diagrama fuente."""
    try:
        origen = os.path.getmtime(ruta_origen)
        return all(os.path.getmtime(s) >= origen for s in salidas if s)
    except OSError:
        return False


def crear_diagrama(
    referencia: str, ruta_origen: str, out_png: str, out_pdf: str, out_svg: str | None = None
) -> Diagrama:
    """`out_svg` vacío o None guarda el SVG junto al PNG.

    Las salidas se nombran por el nombre base del archivo fuente, así que
    ``flujo.mmd`` y ``flujo.drawio`` producirían el mismo ``flujo.svg``.
    """
    nombre_base = os.path.splitext(os.path.basename(ruta_origen))[0]
    return Diagrama(
        referencia=referencia,
        ruta_origen=ruta_origen,
        ruta_png=os.path.join(out_png, f"{nombre_base}.png"),
        ruta_pdf=os.path.join(out_pdf, f"{nombre_base}.pdf"),
        ruta_svg=os.path.join(out_svg or out_png, f"{nombre_base}.svg"),
    )


def obtener_salida_diagramas(docs_dir: str, diagramas_out: str | None = None) -> str:
    return salida_diagramas(docs_dir, diagramas_out)
