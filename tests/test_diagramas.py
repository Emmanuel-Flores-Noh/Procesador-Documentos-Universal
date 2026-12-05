import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from pdu.diagramas.descubrimiento import detectar_diagramas_mermaid, resolver_ruta_diagrama, esta_actualizado
from pdu.diagramas.filtros import _imprimir_error_mmdc


def test_detectar_referencias_ignora_bloques_de_codigo():
    with tempfile.TemporaryDirectory() as d:
        md = os.path.join(d, "a.md")
        with open(md, "w", encoding="utf-8") as f:
            f.write("![d](diag.mmd)\n![r](red.drawio)\n![e](editable.drawio.svg)\n```\n![x](nope.mmd)\n```\n")
        refs = detectar_diagramas_mermaid([md])
        assert refs == ["diag.mmd", "red.drawio"]


def test_resolver_ruta_candidatos(tmp_path):
    docs = tmp_path / "docs"
    (docs / "diagramas").mkdir(parents=True)
    (docs / "diagramas" / "flujo.mmd").write_text("graph TD;A-->B")
    res = resolver_ruta_diagrama("flujo", str(docs), str(docs / "markdown" / "P"))
    assert res is not None and res.endswith("flujo.mmd")


def test_esta_actualizado_false_si_falta(tmp_path):
    mmd = tmp_path / "a.mmd"
    mmd.write_text("x")
    assert esta_actualizado(str(mmd), str(tmp_path / "a.png"), str(tmp_path / "a.pdf")) is False


def test_esta_actualizado_exige_svg(tmp_path):
    mmd = tmp_path / "a.mmd"
    mmd.write_text("x")
    for ext in ("png", "pdf"):
        (tmp_path / f"a.{ext}").write_text("x")
    salidas = [str(tmp_path / f"a.{e}") for e in ("png", "pdf")]
    assert esta_actualizado(str(mmd), *salidas) is True
    assert esta_actualizado(str(mmd), *salidas, str(tmp_path / "a.svg")) is False


def test_crear_diagrama_rutas_svg(tmp_path):
    from pdu.diagramas.descubrimiento import crear_diagrama
    d = crear_diagrama("flujo", "/x/flujo.mmd", "/o/png", "/o/pdf", "/o/svg")
    assert d.ruta_svg == os.path.join("/o/svg", "flujo.svg")


def test_compilar_diagrama_genera_svg_con_config(tmp_path):
    from pdu.diagramas import compilador
    llamadas = []
    with patch.object(compilador, "_ejecutar_mmdc", lambda *a: llamadas.append(a)):
        ok = compilador.compilar_diagrama(
            "a.mmd", str(tmp_path / "png" / "a.png"), str(tmp_path / "pdf" / "a.pdf"), "pp.json", "mmdc",
            ruta_svg=str(tmp_path / "svg" / "a.svg"), config_mermaid="cfg.json",
        )
    assert ok
    assert [Path(a[3]).suffix for a in llamadas] == [".png", ".pdf", ".svg"]
    assert llamadas[-1][4] == "cfg.json" and llamadas[0][4] is None
    assert (tmp_path / "svg").is_dir()


def test_sustituir_diagramas_usa_svg(tmp_path):
    from pdu.markdown.imagenes import PATRON_MMD, reemplazar_diagramas_por_svg
    (tmp_path / "flujo.svg").write_text("<svg/>")
    res = PATRON_MMD.sub(lambda m: reemplazar_diagramas_por_svg(m, str(tmp_path)), "![F](flujo.mmd)")
    assert res == f"![F]({(tmp_path / 'flujo.svg').as_uri()})"


def test_resolver_ruta_drawio(tmp_path):
    docs = tmp_path / "docs"
    (docs / "diagramas").mkdir(parents=True)
    (docs / "diagramas" / "red.drawio").write_text("<mxfile/>")
    (docs / "diagramas" / "red.mmd").write_text("graph TD;A-->B")
    assert resolver_ruta_diagrama("red.drawio", str(docs), str(docs)).endswith("red.drawio")
    assert resolver_ruta_diagrama("red.mmd", str(docs), str(docs)).endswith("red.mmd")
    assert resolver_ruta_diagrama("red", str(docs), str(docs)).endswith("red.mmd")


def test_buscar_archivos_incluye_drawio(tmp_path):
    from pdu.diagramas.descubrimiento import archivos_diagrama_de_entrada
    for nombre in ("a.mmd", "b.drawio", "c.drawio.svg", "d.txt"):
        (tmp_path / nombre).write_text("x")
    assert [Path(a).name for a in archivos_diagrama_de_entrada(str(tmp_path))] == ["a.mmd", "b.drawio"]


def test_tipo_de_diagrama():
    from pdu.diagramas.descubrimiento import crear_diagrama
    assert crear_diagrama("r", "/x/red.drawio", "/o", "/o").tipo == "drawio"
    assert crear_diagrama("f", "/x/flujo.mmd", "/o", "/o").tipo == "mermaid"


def test_compilar_drawio_comandos(tmp_path):
    from pdu.diagramas import compilador

    comandos = []

    def falso_run(comando, **kwargs):
        comandos.append(comando)
        Path(comando[comando.index("--output") + 1]).write_text("x")
        return compilador.subprocess.CompletedProcess(comando, 0, "", "")

    salidas = [str(tmp_path / d / f"red.{d}") for d in ("png", "pdf", "svg")]
    with patch.object(compilador, "prefijo_sin_pantalla", lambda: []), \
            patch.object(compilador.subprocess, "run", falso_run):
        ok = compilador.compilar_drawio("red.drawio", salidas[0], salidas[1], "drawio", ruta_svg=salidas[2])
    assert ok
    assert [c[c.index("--format") + 1] for c in comandos] == ["png", "pdf", "svg"]
    assert "--transparent" in comandos[0] and "--crop" in comandos[1]
    assert all(c[0] == "drawio" and c[-1] == "red.drawio" for c in comandos)


def test_compilar_drawio_falla_si_no_genera_salida(tmp_path, capsys):
    from pdu.diagramas import compilador

    vacio = lambda comando, **kw: compilador.subprocess.CompletedProcess(comando, 0, "", "")
    with patch.object(compilador, "prefijo_sin_pantalla", lambda: []), \
            patch.object(compilador.subprocess, "run", vacio):
        ok = compilador.compilar_drawio("red.drawio", str(tmp_path / "r.png"), str(tmp_path / "r.pdf"), "drawio")
    assert not ok
    assert "[Error] red.drawio" in capsys.readouterr().out


def test_falta_drawio_no_bloquea_mermaid_en_documento(tmp_path, capsys):
    from pdu.diagramas import filtros
    from pdu.diagramas.descubrimiento import crear_diagrama
    from pdu.nucleo.contextos import ContextoDiagramas

    ctx = ContextoDiagramas(docs_dir=str(tmp_path), out_png="png", out_pdf="pdf")
    ctx.pendientes = [crear_diagrama("f", "/x/f.mmd", "o", "o"), crear_diagrama("r", "/x/r.drawio", "o", "o")]
    with patch.object(filtros, "buscar_mmdc", lambda: "mmdc"), patch.object(filtros, "buscar_drawio", lambda: None):
        filtros.VerificarDependencias(obligatorio=False).procesar(ctx)
    assert [d.tipo for d in ctx.pendientes] == ["mermaid"]
    assert "draw.io Desktop" in capsys.readouterr().out


def test_falta_drawio_obligatorio_aborta(tmp_path):
    import pytest
    from pdu.diagramas import filtros
    from pdu.diagramas.descubrimiento import crear_diagrama
    from pdu.nucleo.contextos import ContextoDiagramas
    from pdu.nucleo.errores import DependenciaFaltante

    ctx = ContextoDiagramas(docs_dir=str(tmp_path), out_png="png", out_pdf="pdf")
    ctx.pendientes = [crear_diagrama("r", "/x/r.drawio", "o", "o")]
    with patch.object(filtros, "buscar_drawio", lambda: None), pytest.raises(DependenciaFaltante):
        filtros.VerificarDependencias(obligatorio=True).procesar(ctx)
    assert ctx.dependencias_ok is False


def test_sustituir_drawio_usa_svg(tmp_path):
    from pdu.markdown.imagenes import PATRON_DIAGRAMA, PATRON_IMG, reemplazar_diagramas_por_svg, reemplazar_imagenes_locales
    (tmp_path / "red.svg").write_text("<svg/>")
    res = PATRON_DIAGRAMA.sub(lambda m: reemplazar_diagramas_por_svg(m, str(tmp_path)), "![R](red.drawio)")
    assert res == f"![R]({(tmp_path / 'red.svg').as_uri()})"
    # Las imágenes editables de draw.io (.drawio.svg) se tratan como imágenes normales.
    (tmp_path / "e.drawio.svg").write_text("<svg/>")
    md = "![E](e.drawio.svg)"
    assert PATRON_DIAGRAMA.sub("X", md) == md
    assert (tmp_path / "e.drawio.svg").as_uri() in PATRON_IMG.sub(lambda m: reemplazar_imagenes_locales(m, str(tmp_path)), md)


def test_limpiar_svg_drawio_quita_aviso(tmp_path):
    from pdu.diagramas.compilador import _limpiar_svg_drawio
    etiqueta = ('<switch><foreignObject requiredFeatures="http://www.w3.org/TR/SVG11/feature#Extensibility">'
                '<div>Hola</div></foreignObject><text>Hola</text></switch>')
    aviso = ('<switch><g requiredFeatures="http://www.w3.org/TR/SVG11/feature#Extensibility"/>'
             '<a transform="translate(0,-5)" xlink:href="https://www.drawio.com/doc/faq/svg-export-text-problems">'
             '<text>Text is not SVG - cannot display</text></a></switch>')
    svg = tmp_path / "r.svg"
    svg.write_text(f"<svg>{etiqueta}{aviso}</svg>", encoding="utf-8")
    _limpiar_svg_drawio(str(svg))
    assert svg.read_text(encoding="utf-8") == f"<svg>{etiqueta}</svg>"
