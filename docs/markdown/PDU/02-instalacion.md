# Instalación

## Instalación del paquete

```bash
pip install .
# o en desarrollo
pip install -e .
```

Dependencias principales: `markdown`, `pygments`, `weasyprint`, `ziamath`.

## Configuración local completa

Ejecuta el script de configuración:

```bash
./setup-local.sh        # Linux/macOS
setup-local.cmd         # Windows
```

El script:

- crea un entorno virtual compartido;
- instala `pdu` y sus dependencias;
- instala Mermaid CLI en `<data_dir>/bin`;
- deja disponible la carpeta de estilos de usuario.

## draw.io Desktop (opcional)

Solo hace falta para compilar diagramas `.drawio`. No lo instala `setup-local`:

```bash
sudo pacman -S drawio-desktop      # Arch / CachyOS
```

En otros sistemas, descárgalo de <https://github.com/jgraph/drawio-desktop/releases>.
`pdu` lo busca en el `PATH` (`drawio`), en las rutas de instalación habituales o en
la variable `DRAWIO_PATH`. En servidores sin pantalla (CI) instala también `xvfb`:
`pdu` usará `xvfb-run` automáticamente.

Si no quieres instalarlo, guarda el diagrama desde draw.io como **SVG editable**
(`nombre.drawio.svg`) y enlázalo como una imagen normal: no necesita compilarse.

## Directorio de datos

- Linux: `~/.local/share/pdu`
- Windows: `%APPDATA%\pdu`

Subcarpetas relevantes:

- `bin/`: binarios (Mermaid CLI).
- `estilos/`: estilos CSS de usuario.
- `puppeteer-config.json`: configuración generada para Mermaid CLI.

![Directorio de datos y estilos](datos-estilos.mmd)
