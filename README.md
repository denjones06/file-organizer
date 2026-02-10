# Downloads Organizer

Aplicación web con Streamlit para organizar tu carpeta de Descargas en macOS, con clasificación inteligente usando Claude AI para imágenes.

## Características

- **Clasificación con IA**: Las imágenes son analizadas por Claude Vision que determina la categoría y explica por qué
- **Flujo IA-first**: Para imágenes, primero analiza con IA y luego decide el destino (no al revés)
- **Clasificación por reglas**: Archivos no-imagen se clasifican por keywords en nombre y contenido
- **Extracción de contenido**: Lee PDFs y usa OCR en imágenes para mejor clasificación
- **Interfaz web compacta**: Dashboard sin scroll, todo visible en una pantalla
- **Aprobación paso a paso**: Revisa y aprueba cada acción antes de ejecutarla
- **Modo seguro**: No borra archivos, solo mueve. Opción de enviar a papelera
- **Dry Run**: Simula las acciones sin mover nada

## Cómo funciona

### Para imágenes (con API key de Claude):
1. La imagen es enviada a Claude Vision
2. Claude analiza el contenido visual
3. Devuelve: descripción, categoría sugerida, y razón de la decisión
4. El archivo va directamente a la carpeta de esa categoría

### Para otros archivos:
1. Se extrae texto del archivo (PDF, OCR de imágenes)
2. Se buscan keywords en nombre y contenido
3. Se asigna la carpeta con mejor coincidencia
4. Los archivos con baja confianza van a `00_Pendiente_Revisar`

## Requisitos

- macOS Sonoma 14.x
- Python 3.9+
- API Key de Anthropic (opcional, para clasificación de imágenes con IA)
- Tesseract (opcional, para OCR)

## Instalación

```bash
cd ~/Desktop/organizacion-downloads

# Crear venv
python3 -m venv venv

# Activar
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

### Tesseract (opcional, para OCR)

```bash
brew install tesseract
brew install tesseract-lang
```

## Uso

### Iniciar la aplicación

```bash
cd ~/Desktop/organizacion-downloads
source venv/bin/activate
streamlit run app.py
```

Se abrirá en el navegador en `http://localhost:8501`

### Configuración (Sidebar)

1. **Carpeta**: Ruta de la carpeta a organizar (default: ~/Downloads)
2. **Dry Run**: Actívalo para simular sin mover archivos
3. **API Key Anthropic**: Ingresa tu key para activar clasificación con IA
4. **ESCANEAR**: Inicia el análisis

### Revisión de archivos

Para cada archivo verás:
- Preview (imagen o texto extraído)
- Nombre del archivo
- Descripción de IA (si aplica)
- Razón de la clasificación de IA
- Destino propuesto
- Tamaño y fecha

### Acciones

| Botón | Acción |
|-------|--------|
| Aprobar | Mueve el archivo al destino |
| Saltar | Pasa al siguiente sin mover |
| Papelera | Envía a la papelera del sistema |
| Reiniciar | Vuelve a escanear |

### Cambiar destino

Usa el selector de destino para elegir otra carpeta, o escribe una subcarpeta nueva.

## Categorías de IA para imágenes

Cuando usas la API de Claude, las imágenes se clasifican en:

- Auto, Memes, Capturas, Fotos, Recibos
- Documentos, Trabajo, Arte, Comida
- Viajes, Mascotas, Screenshots, Otros

## Carpetas base (para otros archivos)

| Carpeta | Contenido |
|---------|-----------|
| `00_Pendiente_Revisar` | Archivos con baja confianza |
| `Perfil_profesional` | CV, títulos, certificados |
| `Estudios` | Constancias, tesis, apuntes |
| `Trabajo` | Contratos, nóminas, proyectos |
| `Finanzas_y_tramites` | Facturas, impuestos, IDs |
| `Viajes` | Boletos, reservaciones |
| `Otros` | Capturas, imágenes varias |

## ¿Cuándo está ordenada la carpeta?

El sistema considera que Downloads está ordenado cuando:
- No hay archivos sueltos en la raíz de Downloads
- Solo quedan carpetas (las de destino)

Al escanear, si no hay archivos para organizar, verás el mensaje "No hay archivos para organizar".

## Personalización

### Agregar reglas de clasificación

Edita `config.py` y agrega reglas en `CLASSIFICATION_RULES`:

```python
{
    "name": "Mi Categoría",
    "keywords": ["palabra1", "palabra2"],
    "folder": "Mi_Carpeta",
    "subfolder": "Subcarpeta",
    "confidence_boost": 0.2,
    "file_types": [".pdf", ".docx"],
},
```

## Estructura del proyecto

```
organizacion-downloads/
├── app.py            # Interfaz Streamlit
├── organizer.py      # Lógica de clasificación
├── config.py         # Configuración y reglas
├── main.py           # GUI Tkinter (legacy)
├── requirements.txt  # Dependencias
├── README.md         # Documentación
└── venv/             # Entorno virtual
```

## Logs

Las acciones se registran en:
```
~/Downloads/Downloads_Organizer_Log.txt
```

## Licencia

Uso personal.
