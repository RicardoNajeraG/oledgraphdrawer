# OledGraphDrawer

Editor visual de escritorio para diseñar pantallas OLED y generar código C/C++ compatible con **u8g2** para **ESP-IDF**.

Inspirado en [Lopaka](https://lopaka.app), con soporte para pantallas monocromas y bicolor (p.ej. SSD1306 128×64 con zona amarilla de 16px y zona azul de 48px), editor de animaciones con onion skinning, y exportación directa a código C/C++.



## Características

- **Configuración de display**: resoluciones predefinidas y personalizadas, modo mono/bicolor con definición de zonas por color
- **Canvas interactivo**: grilla de píxeles con zoom (rueda del mouse) y pan (clic medio), renderizado fiel al hardware
- **Herramientas de dibujo**: lápiz, borrador, línea (Bresenham), rectángulo, elipse, relleno (flood fill), texto (fuentes u8g2)
- **Sistema de capas**: agregar, eliminar, renombrar, reordenar, visibilidad y bloqueo independientes
- **Importación de imágenes**: PNG/JPG convertidos a monocromo con umbral configurable
- **Persistencia**: formatos propios `.OGDImage` y `.OGDAnimation` (JSON)
- **Undo/Redo**: historial de hasta 50 pasos
- **Generación de código C/C++**: arrays XBM, funciones de dibujo, soporte bicolor, ejemplo FreeRTOS para animaciones
- **Editor de animaciones**: gestión de frames, tira de frames con thumbnails, onion skinning configurable
- **Reproducción**: play/pause/stop con FPS ajustable y loop
- **GIF**: importar GIF animados a frames, exportar animación como GIF

## Stack tecnológico


| Componente   | Tecnología                 |
| ------------ | -------------------------- |
| Lenguaje     | Python 3.11+               |
| UI           | PySide6 (QtWidgets)        |
| Bitmaps      | NumPy                      |
| Imágenes/GIF | Pillow                     |
| Arquitectura | MVP (Model-View-Presenter) |
| Packaging    | PyInstaller                |
| CI/CD        | GitHub Actions             |


## Instalación para desarrollo

### Requisitos previos

- Python 3.11 o superior
- [uv](https://docs.astral.sh/uv/) (gestor de dependencias recomendado)

### Configuración

```bash
# Clonar el repositorio
git clone https://github.com/RicardoNajeraG/oledgraphdrawer.git
cd oledgraphdrawer

# Instalar dependencias con uv
uv sync

# O con pip tradicional
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows
pip install -e ".[dev]"
```

### Ejecutar la aplicación

```bash
# Con uv
uv run oledgraphdrawer

# O directamente
python src/oledgraphdrawer/main.py
```

## Formatos de archivo

### `.OGDImage` — Imagen estática

Archivo JSON con configuración del display y capas como bitmaps en base64.

```json
{
  "format": "OGDImage",
  "version": "1.0",
  "display": { "width": 128, "height": 64, "type": "mono", ... },
  "layers": [
    { "id": "...", "name": "Layer 1", "bitmap": "<base64>", ... }
  ]
}
```

### `.OGDAnimation` — Secuencia de animación

Archivo JSON con configuración del display, FPS, y array de frames (cada frame contiene sus propias capas).

```json
{
  "format": "OGDAnimation",
  "version": "1.0",
  "display": { ... },
  "fps": 10,
  "frames": [
    { "id": "...", "name": "Frame 1", "layers": [...] }
  ]
}
```

## Compilar el ejecutable (.exe)

```bash
# Instalar dependencias de desarrollo
uv sync --group dev

# Compilar recursos Qt (si aplica)
python scripts/compile_resources.py

# Generar el ejecutable
pyinstaller oledgraphdrawer.spec

# El .exe se genera en dist/OledGraphDrawer.exe
```

### Release automático

Al crear un **Release** en GitHub, el workflow de GitHub Actions compila automáticamente el `.exe` para Windows y lo adjunta como asset del release.

## Atajos de teclado


| Atajo          | Acción                      |
| -------------- | --------------------------- |
| `Ctrl+N`       | Nueva imagen                |
| `Ctrl+O`       | Abrir archivo               |
| `Ctrl+S`       | Guardar                     |
| `Ctrl+Shift+S` | Guardar como                |
| `Ctrl+Z`       | Deshacer                    |
| `Ctrl+Y`       | Rehacer                     |
| `[`            | Frame anterior (animación)  |
| `]`            | Frame siguiente (animación) |


## Licencia

MIT