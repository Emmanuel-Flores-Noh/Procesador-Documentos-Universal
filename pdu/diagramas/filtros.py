"""Filtros de la etapa de diagramas."""
from __future__ import annotations

import os

from ..nucleo.contextos import ContextoDiagramas
from ..nucleo.errores import DependenciaFaltante
from ..nucleo.rutas import preparar_directorios
from .compilador import compilar_varios
from .descubrimiento import (
    archivos_diagrama_de_entrada,
    crear_diagrama,
    detectar_diagramas,
    esta_actualizado,
    resolver_ruta_diagrama,
)
from .entorno import (
    MENSAJE_DRAWIO_FALTANTE,
    MENSAJE_MMDC_FALTANTE,
    buscar_drawio,
    buscar_mmdc,
    preparar_config_mermaid_svg,
    preparar_puppeteer,
)


def _imprimir_error_mmdc() -> None:
    print(MENSAJE_MMDC_FALTANTE)


def _avisar_nombres_repetidos(diagramas) -> None:
    """Avisa si dos diagramas (p. ej. ``flujo.mmd`` y ``flujo.drawio``) escribirían la misma salida."""
    vistos: dict[str, str] = {}
    for d in diagramas:
        anterior = vistos.setdefault(d.ruta_svg or d.ruta_png, d.ruta_origen)
        if anterior != d.ruta_origen:
            print(
                f"  [Advertencia] '{os.path.basename(anterior)}' y '{d.nombre}' generan la misma salida; "
                "renombra uno de ellos."
            )


class DescubrirArchivos:
    """Añade al contexto los diagramas (.mmd y .drawio) de una carpeta o una lista de archivos."""
    nombre = "descubrir-archivos"

    def __init__(self, origen):
        self.origen = origen

    def procesar(self, ctx: ContextoDiagramas) -> ContextoDiagramas:
        if isinstance(self.origen, (list, tuple)):
            archivos = list(self.origen)
        else:
            archivos = archivos_diagrama_de_entrada(self.origen)
        if not archivos:
            print(f"No se encontraron diagramas (.mmd o .drawio) en '{self.origen}'.")
        ctx.diagramas = [
            crear_diagrama(os.path.basename(r), r, ctx.out_png, ctx.out_pdf, ctx.out_svg) for r in archivos
        ]
        _avisar_nombres_repetidos(ctx.diagramas)
        return ctx


class DetectarReferencias:
    """Lee los .md del documento y anota los diagramas que referencian."""
    nombre = "detectar-referencias"

    def procesar(self, ctx: ContextoDiagramas) -> ContextoDiagramas:
        ctx.referencias = detectar_diagramas(ctx.archivos_md)
        return ctx


class ResolverRutas:
    nombre = "resolver-rutas"

    def procesar(self, ctx: ContextoDiagramas) -> ContextoDiagramas:
        for referencia in ctx.referencias:
            ruta = resolver_ruta_diagrama(referencia, ctx.docs_dir, ctx.subcarpeta or "")
            if ruta is None:
                print(f"  [Advertencia] No se encontró el diagrama '{referencia}'.")
                continue
            ctx.diagramas.append(crear_diagrama(referencia, ruta, ctx.out_png, ctx.out_pdf, ctx.out_svg))
        _avisar_nombres_repetidos(ctx.diagramas)
        return ctx


class OmitirActualizados:
    """Deja en `ctx.pendientes` solo los diagramas cuyo PNG/PDF/SVG está desactualizado."""
    nombre = "omitir-actualizados"

    def __init__(self, forzar: bool = False, informar: bool = True):
        self.forzar = forzar
        self.informar = informar

    def procesar(self, ctx: ContextoDiagramas) -> ContextoDiagramas:
        if self.forzar:
            ctx.pendientes = list(ctx.diagramas)
            return ctx
        ctx.pendientes = [
            d for d in ctx.diagramas if not esta_actualizado(d.ruta_origen, d.ruta_png, d.ruta_pdf, d.ruta_svg)
        ]
        al_dia = len(ctx.diagramas) - len(ctx.pendientes)
        if al_dia and self.informar:
            print(f"  {al_dia} diagrama(s) ya al día (usa --forzar para recompilar).")
        return ctx


class VerificarDependencias:
    """Localiza `mmdc` y/o draw.io según el tipo de los diagramas pendientes.

    Si falta alguno y es obligatorio, aborta la tubería; si no, avisa y omite
    solo los diagramas de ese tipo.
    """
    nombre = "verificar-dependencias"

    def __init__(self, obligatorio: bool = True):
        self.obligatorio = obligatorio

    def procesar(self, ctx: ContextoDiagramas) -> ContextoDiagramas:
        tipos = {d.tipo for d in ctx.pendientes}
        faltan: dict[str, tuple[str, str]] = {}
        if "mermaid" in tipos:
            ctx.mmdc = ctx.mmdc or buscar_mmdc()
            if ctx.mmdc is None:
                faltan["mermaid"] = ("Mermaid CLI (mmdc)", MENSAJE_MMDC_FALTANTE)
        if "drawio" in tipos:
            ctx.drawio = ctx.drawio or buscar_drawio()
            if ctx.drawio is None:
                faltan["drawio"] = ("draw.io Desktop", MENSAJE_DRAWIO_FALTANTE)
        if not faltan:
            return ctx
        if self.obligatorio:
            ctx.dependencias_ok = False
            for _, mensaje in faltan.values():
                print(mensaje)
            raise DependenciaFaltante("No se encontró " + " ni ".join(n for n, _ in faltan.values()) + ".")
        for _, mensaje in faltan.values():
            print("  [Advertencia] " + mensaje)
        ctx.pendientes = [d for d in ctx.pendientes if d.tipo not in faltan]
        return ctx


class PrepararSalidas:
    nombre = "preparar-salidas"

    def procesar(self, ctx: ContextoDiagramas) -> ContextoDiagramas:
        if not ctx.pendientes or not ctx.dependencias_ok:
            return ctx
        preparar_directorios([ctx.out_png, ctx.out_pdf, ctx.out_svg or ctx.out_png])
        if not any(d.tipo == "mermaid" for d in ctx.pendientes):
            return ctx  # la configuración de Puppeteer/Mermaid solo la usa mmdc
        if ctx.config_puppeteer is None:
            ctx.config_puppeteer = preparar_puppeteer()
        if ctx.config_mermaid is None:
            ctx.config_mermaid = preparar_config_mermaid_svg()
        return ctx


class CompilarPendientes:
    nombre = "compilar-pendientes"

    def procesar(self, ctx: ContextoDiagramas) -> ContextoDiagramas:
        if not ctx.pendientes or not ctx.dependencias_ok:
            return ctx
        compilados, fallidos = compilar_varios(
            ctx.pendientes, ctx.config_puppeteer, ctx.mmdc, ctx.trabajos,
            config_mermaid=ctx.config_mermaid, drawio=ctx.drawio,
        )
        ctx.compilados += compilados
        ctx.fallidos += fallidos
        return ctx
