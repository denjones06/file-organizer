#!/bin/bash
# ============================================
# Downloads Organizer - Script de Instalación
# ============================================

set -e  # Salir si hay errores

echo "=========================================="
echo "   Downloads Organizer - Instalación"
echo "=========================================="
echo ""

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Directorio del proyecto
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

echo "Directorio del proyecto: $PROJECT_DIR"
echo ""

# ============================================
# 1. Verificar Python de Homebrew
# ============================================
echo "1. Verificando Python..."

PYTHON_PATH="/opt/homebrew/bin/python3"

if [ ! -f "$PYTHON_PATH" ]; then
    echo -e "${RED}Error: Python no encontrado en $PYTHON_PATH${NC}"
    echo ""
    echo "Instala Python con Homebrew:"
    echo "  brew install python"
    exit 1
fi

PYTHON_VERSION=$($PYTHON_PATH --version 2>&1)
echo -e "${GREEN}   OK: $PYTHON_VERSION encontrado${NC}"

# Verificar arquitectura
ARCH=$(file $PYTHON_PATH | grep -o 'arm64\|x86_64')
if [ "$ARCH" = "arm64" ]; then
    echo -e "${GREEN}   OK: Python nativo para Apple Silicon${NC}"
else
    echo -e "${YELLOW}   Advertencia: Python no es nativo ARM64${NC}"
fi

echo ""

# ============================================
# 2. Crear entorno virtual
# ============================================
echo "2. Creando entorno virtual..."

if [ -d "venv" ]; then
    echo -e "${YELLOW}   El venv ya existe. ¿Recrear? (s/N)${NC}"
    read -r response
    if [[ "$response" =~ ^[Ss]$ ]]; then
        rm -rf venv
        $PYTHON_PATH -m venv venv
        echo -e "${GREEN}   OK: venv recreado${NC}"
    else
        echo "   Usando venv existente"
    fi
else
    $PYTHON_PATH -m venv venv
    echo -e "${GREEN}   OK: venv creado${NC}"
fi

echo ""

# ============================================
# 3. Activar venv e instalar dependencias
# ============================================
echo "3. Instalando dependencias..."

source venv/bin/activate

# Actualizar pip
pip install --upgrade pip --quiet

# Instalar dependencias
pip install -r requirements.txt --quiet

echo -e "${GREEN}   OK: Dependencias instaladas${NC}"
echo ""

# ============================================
# 4. Verificar Tkinter
# ============================================
echo "4. Verificando Tkinter..."

if python -c "import tkinter" 2>/dev/null; then
    echo -e "${GREEN}   OK: Tkinter disponible${NC}"
else
    echo -e "${RED}   Error: Tkinter no disponible${NC}"
    echo ""
    echo "   Instala con: brew reinstall python-tk@3.11"
    exit 1
fi

echo ""

# ============================================
# 5. Verificar dependencias opcionales
# ============================================
echo "5. Verificando dependencias opcionales..."

# PDF
if python -c "import pypdf" 2>/dev/null; then
    echo -e "${GREEN}   OK: pypdf disponible (lectura de PDFs)${NC}"
else
    echo -e "${YELLOW}   Advertencia: pypdf no disponible${NC}"
fi

# OCR
if command -v tesseract &> /dev/null; then
    TESS_VERSION=$(tesseract --version 2>&1 | head -n 1)
    echo -e "${GREEN}   OK: $TESS_VERSION${NC}"

    if python -c "import pytesseract" 2>/dev/null; then
        echo -e "${GREEN}   OK: pytesseract disponible (OCR)${NC}"
    else
        echo -e "${YELLOW}   Advertencia: pytesseract no instalado${NC}"
    fi
else
    echo -e "${YELLOW}   Advertencia: tesseract no instalado (OCR deshabilitado)${NC}"
    echo "   Para instalar: brew install tesseract tesseract-lang"
fi

echo ""

# ============================================
# 6. Configurar launcher del escritorio
# ============================================
echo "6. Configurando launcher..."

LAUNCHER="$HOME/Desktop/DownloadsOrganizer.command"

if [ -f "$LAUNCHER" ]; then
    chmod +x "$LAUNCHER"
    echo -e "${GREEN}   OK: $LAUNCHER configurado${NC}"
else
    echo -e "${YELLOW}   Advertencia: Launcher no encontrado en Escritorio${NC}"
fi

echo ""

# ============================================
# Resumen
# ============================================
echo "=========================================="
echo -e "${GREEN}   Instalación completada${NC}"
echo "=========================================="
echo ""
echo "Para ejecutar:"
echo ""
echo "  Opción 1: Doble clic en DownloadsOrganizer.command"
echo ""
echo "  Opción 2: Desde terminal:"
echo "    cd $PROJECT_DIR"
echo "    source venv/bin/activate"
echo "    python main.py"
echo ""
echo "  Opción 3: Desde VS Code:"
echo "    1. Abre la carpeta del proyecto"
echo "    2. Selecciona el intérprete: ./venv/bin/python"
echo "    3. Ejecuta main.py"
echo ""

# Desactivar venv
deactivate 2>/dev/null || true
