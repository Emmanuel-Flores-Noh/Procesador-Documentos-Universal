"""Contextos (dataclasses) que fluyen por las tuberías."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class Documento:
    """Un documento final: una carpeta con uno o varios .md que forman un PDF."""
    subcarpeta: str
    nombre: str
    archivos_md: list[str]


@dataclass
class Diagrama:
    referencia: str
    ruta_origen: str  # archivo fuente: .mmd (Mermaid) o .drawio (draw.io)
    ruta_png: str = ""
    ruta_pdf: str = ""
    ruta_svg: str = ""

    @property
    def nombre(self) -> str:
        return os.path.basename(self.ruta_origen)

    @property
    def tipo(self) -> str:
        """``"drawio"`` o ``"mermaid"`` según la extensión del archivo fuente."""
        return "drawio" if self.ruta_origen.lower().endswith(".drawio") else "mermaid"

    @property
    def ruta_mmd(self) -> str:
        """Alias de compatibilidad de `ruta_origen`."""
        return self.ruta_origen


@dataclass
class ContextoDiagramas:
    docs_dir: str
    out_png: str
    out_pdf: str
    out_svg: str = ""
    archivos_md: list[str] = field(default_factory=list)
    subcarpeta: str | None = None
    referencias: list[str] = field(default_factory=list)
    diagramas: list[Diagrama] = field(default_factory=list)
    pendientes: list[Diagrama] = field(default_factory=list)
    mmdc: str | None = None
    drawio: str | None = None
    config_puppeteer: str | None = None
    config_mermaid: str | None = None
    dependencias_ok: bool = True
    trabajos: int | None = None
    compilados: int = 0
    fallidos: int = 0


@dataclass
class TextoProtegido:
    texto: str
    bloques: list[str] = field(default_factory=list)


@dataclass
class ContextoDocumento:
    documento: Documento
    docs_dir: str
    out_docs: str
    diagramas_out: str
    estilo: str = "default"
    css: str = ""
    texto: str = ""
    bloques_codigo: list[str] = field(default_factory=list)
    html_body: str = ""
    html_completo: str = ""
    ruta_pdf: str = ""
    trabajos: int | None = None
    fallo: str | None = None

    @property
    def dir_png(self) -> str:
        return os.path.join(self.diagramas_out, "png")

    @property
    def dir_svg(self) -> str:
        return os.path.join(self.diagramas_out, "svg")
