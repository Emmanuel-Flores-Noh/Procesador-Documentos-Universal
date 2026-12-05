# pdu — Procesador Universal de Documentos

CLI para procesar diagramas Mermaid y draw.io, fórmulas LaTeX y documentos Markdown a PDF.

Para los diagramas `.drawio` hace falta [draw.io Desktop](https://github.com/jgraph/drawio-desktop/releases)
(en Arch/CachyOS: `sudo pacman -S drawio-desktop`).

## Instalación

```bash
pip install .
# o en desarrollo
pip install -e .
```

## Uso

```bash
pdu                 # pipeline completo (docs)
pdu all docs
pdu diagramas docs
pdu latex docs
pdu markdown docs
pdu --help
```

Los estilos de usuario se pueden añadir en `~/.local/share/pdu/estilos` (Linux) o `%APPDATA%\pdu\estilos` (Windows).
