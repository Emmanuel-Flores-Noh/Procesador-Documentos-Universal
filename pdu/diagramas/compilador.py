"""Compilación de diagramas (Mermaid con `mmdc`, draw.io con draw.io Desktop), secuencial o en paralelo."""
from __future__ import annotations

import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from .entorno import buscar_drawio, buscar_mmdc, prefijo_sin_pantalla

TRABAJOS_MAXIMOS_POR_DEFECTO = 4
ESCALA_PNG_POR_DEFECTO = 3.0


def escala_png() -> float:
    """Factor de escala de los PNG: $PDU_ESCALA_PNG o 3.

    A escala 1 Mermaid y draw.io rasterizan a 96 ppp (unos 800 px de ancho),
    lo que deja los PNG borrosos e ilegibles al ampliarlos o imprimirlos.
    PDF y SVG son vectoriales y no se ven afectados.
    """
    valor = os.environ.get("PDU_ESCALA_PNG", "").strip().replace(",", ".")
    try:
        escala = float(valor)
    except ValueError:
        return ESCALA_PNG_POR_DEFECTO
    return escala if 0 < escala <= 10 else ESCALA_PNG_POR_DEFECTO


def _formato_escala(escala: float) -> str:
    return f"{escala:g}"


def trabajos_por_defecto() -> int:
    """Número de procesos `mmdc` simultáneos: $PDU_JOBS o min(4, núcleos)."""
    valor = os.environ.get("PDU_JOBS")
    if valor and valor.isdigit() and int(valor) > 0:
        return int(valor)
    return max(1, min(TRABAJOS_MAXIMOS_POR_DEFECTO, os.cpu_count() or 1))


def _ejecutar_mmdc(mmdc: str, config: str, entrada: str, salida: str, config_mermaid: str | None = None) -> None:
    comando = [mmdc, "-q", "-p", config, "-i", entrada, "-o", salida, "-b", "transparent"]
    if salida.lower().endswith(".png"):
        comando += ["-s", _formato_escala(escala_png())]
    if config_mermaid:
        comando += ["-c", config_mermaid]
    resultado = subprocess.run(
        comando,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if resultado.returncode != 0:
        detalle = (resultado.stderr or "").strip().splitlines()
        raise RuntimeError(detalle[-1] if detalle else f"mmdc terminó con código {resultado.returncode}")


def compilar_diagrama(
    archivo, ruta_png, ruta_pdf, config_puppeteer, mmdc=None, ruta_svg=None, config_mermaid=None
) -> bool:
    """Compila `archivo` (.mmd) a PNG, PDF y (si se indica `ruta_svg`) SVG.

    Devuelve True si se generaron todas las salidas. El SVG se exporta con
    `config_mermaid` (etiquetas SVG nativas, compatibles con WeasyPrint).
    """
    nombre = os.path.basename(archivo)
    mmdc = mmdc or buscar_mmdc()
    if not mmdc:
        print(f"  [Error] {nombre}: no se encontró Mermaid CLI (mmdc).")
        return False
    try:
        salidas = [(ruta_png, None), (ruta_pdf, None)]
        if ruta_svg:
            salidas.append((ruta_svg, config_mermaid))
        for salida, config in salidas:
            os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
            _ejecutar_mmdc(mmdc, config_puppeteer, archivo, salida, config)
    except (RuntimeError, OSError) as e:
        print(f"  [Error] {nombre}: {e}")
        return False
    print(f"  [OK] {nombre} -> {'PNG, PDF y SVG' if ruta_svg else 'PNG y PDF'}")
    return True


# draw.io añade al final de los SVG con etiquetas HTML un aviso «Text is not SVG -
# cannot display» para visores sin <foreignObject>. WeasyPrint sí dibuja esas
# etiquetas, así que el aviso solo aparecería como texto sobrante bajo el diagrama.
_PATRON_AVISO_SVG_DRAWIO = re.compile(
    r'<switch>\s*<g requiredFeatures="[^"]*#Extensibility"\s*/>\s*<a\b[^>]*>.*?</a>\s*</switch>', re.DOTALL
)


def _limpiar_svg_drawio(ruta_svg: str) -> None:
    with open(ruta_svg, encoding="utf-8") as f:
        contenido = f.read()
    limpio = _PATRON_AVISO_SVG_DRAWIO.sub("", contenido)
    if limpio != contenido:
        with open(ruta_svg, "w", encoding="utf-8") as f:
            f.write(limpio)


def _ejecutar_drawio(drawio: str, entrada: str, salida: str) -> None:
    """Exporta la primera página de `entrada` al formato que indica la extensión de `salida`.

    Se fuerza el tema claro: con el tema por defecto (``auto``) el SVG usa
    colores ``light-dark()`` y se vería oscuro en visores con modo oscuro.
    """
    formato = os.path.splitext(salida)[1].lstrip(".").lower()
    comando = [
        *prefijo_sin_pantalla(), drawio, "--export", "--format", formato, "--page-index", "1", "--theme", "light",
    ]
    if formato == "png":
        comando += ["--transparent", "--scale", _formato_escala(escala_png())]
    elif formato == "pdf":
        comando.append("--crop")  # página del tamaño del diagrama, no A4
    comando += ["--output", salida, entrada]
    if os.path.exists(salida):
        os.remove(salida)  # draw.io no siempre falla con código != 0: se comprueba que la salida exista
    resultado = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if resultado.returncode != 0 or not os.path.isfile(salida):
        detalle = [
            linea for linea in (resultado.stderr or resultado.stdout or "").strip().splitlines() if linea.strip()
        ]
        raise RuntimeError(detalle[-1] if detalle else f"draw.io terminó con código {resultado.returncode}")
    if formato == "svg":
        _limpiar_svg_drawio(salida)


def compilar_drawio(archivo, ruta_png, ruta_pdf, drawio=None, ruta_svg=None) -> bool:
    """Compila `archivo` (.drawio) a PNG, PDF y (si se indica `ruta_svg`) SVG.

    Solo se exporta la primera página del diagrama. Devuelve True si se
    generaron todas las salidas.
    """
    nombre = os.path.basename(archivo)
    drawio = drawio or buscar_drawio()
    if not drawio:
        print(f"  [Error] {nombre}: no se encontró draw.io Desktop.")
        return False
    try:
        for salida in (ruta_png, ruta_pdf, ruta_svg):
            if salida:
                os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
                _ejecutar_drawio(drawio, archivo, salida)
    except (RuntimeError, OSError) as e:
        print(f"  [Error] {nombre}: {e}")
        return False
    print(f"  [OK] {nombre} -> {'PNG, PDF y SVG' if ruta_svg else 'PNG y PDF'}")
    return True


def compilar_varios(
    diagramas,
    config_puppeteer,
    mmdc,
    trabajos: int | None = None,
    config_mermaid: str | None = None,
    drawio: str | None = None,
) -> tuple[int, int]:
    """Compila una lista de `Diagrama` en paralelo. Devuelve (compilados, fallidos).

    Cada `mmdc` (y cada draw.io) lanza su propio navegador, así que el
    paralelismo reduce mucho el tiempo total cuando hay varios diagramas.
    """
    diagramas = list(diagramas)
    if not diagramas:
        return 0, 0
    trabajos = max(1, min(trabajos or trabajos_por_defecto(), len(diagramas)))
    modo = f"{trabajos} procesos en paralelo" if trabajos > 1 else "1 proceso"
    print(f"Compilando {len(diagramas)} diagrama(s) con {modo} ...")

    def compilar(d):
        if d.tipo == "drawio":
            return compilar_drawio(d.ruta_origen, d.ruta_png, d.ruta_pdf, drawio, ruta_svg=d.ruta_svg or None)
        return compilar_diagrama(
            d.ruta_origen, d.ruta_png, d.ruta_pdf, config_puppeteer, mmdc,
            ruta_svg=d.ruta_svg or None, config_mermaid=config_mermaid,
        )

    if trabajos == 1:
        resultados = [compilar(d) for d in diagramas]
    else:
        with ThreadPoolExecutor(max_workers=trabajos) as pool:
            resultados = list(pool.map(compilar, diagramas))
    compilados = sum(resultados)
    return compilados, len(resultados) - compilados
