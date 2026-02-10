"""
Configuración y reglas de clasificación para Downloads Organizer.
"""
import os
from pathlib import Path
from typing import Dict, List, Set

# =============================================================================
# RUTAS BASE
# =============================================================================
HOME = Path.home()
DEFAULT_DOWNLOADS = HOME / "Downloads"
LOG_FILE = DEFAULT_DOWNLOADS / "Downloads_Organizer_Log.txt"

# =============================================================================
# CARPETAS DE DESTINO (se crean dentro de Downloads)
# =============================================================================
BASE_FOLDERS = [
    "00_Pendiente_Revisar",
    "Perfil_profesional",
    "Estudios",
    "Trabajo",
    "Finanzas_y_tramites",
    "Viajes",
    "Otros",
    # Categorías para análisis de imágenes con IA
    "Auto",
    "Memes",
    "Capturas",
    "Fotos",
    "Recibos",
    "Documentos",
    "Arte",
    "Comida",
    "Mascotas",
    "Screenshots",
]

# =============================================================================
# ARCHIVOS TEMPORALES A IGNORAR
# =============================================================================
TEMP_EXTENSIONS: Set[str] = {
    ".crdownload",
    ".part",
    ".partial",
    ".download",
    ".tmp",
    ".temp",
    ".downloading",
    ".incomplete",
}

# Archivos de sistema a ignorar
IGNORED_FILES: Set[str] = {
    ".DS_Store",
    ".localized",
    "Thumbs.db",
    "desktop.ini",
    ".com.apple.timemachine.donotpresent",
}

# =============================================================================
# REGLAS DE CLASIFICACIÓN POR TEMA
# =============================================================================
# Cada regla tiene: keywords (en nombre o contenido), folder destino, confianza base

CLASSIFICATION_RULES: List[Dict] = [
    # --- PERFIL PROFESIONAL ---
    {
        "name": "CV / Currículum",
        "keywords": ["cv", "curriculum", "currículum", "resume", "hoja de vida"],
        "folder": "Perfil_profesional",
        "subfolder": "CV",
        "confidence_boost": 0.3,
    },
    {
        "name": "Título / Diploma",
        "keywords": ["titulo", "título", "diploma", "certificado", "grado", "licenciatura",
                     "maestria", "maestría", "doctorado", "bachelor", "master", "degree"],
        "folder": "Perfil_profesional",
        "subfolder": "Titulos_y_certificados",
        "confidence_boost": 0.25,
    },
    {
        "name": "Foto profesional",
        "keywords": ["foto", "photo", "headshot", "portrait", "retrato", "perfil"],
        "folder": "Perfil_profesional",
        "subfolder": "Fotos",
        "confidence_boost": 0.15,
        "file_types": [".jpg", ".jpeg", ".png", ".heic"],
    },
    {
        "name": "Carta de recomendación",
        "keywords": ["recomendacion", "recomendación", "recommendation", "referencia", "reference"],
        "folder": "Perfil_profesional",
        "subfolder": "Recomendaciones",
        "confidence_boost": 0.25,
    },

    # --- ESTUDIOS ---
    {
        "name": "Constancia de estudios",
        "keywords": ["constancia", "escolaridad", "kardex", "transcript", "calificaciones",
                     "notas", "boleta", "historial academico", "historial académico"],
        "folder": "Estudios",
        "subfolder": "Constancias",
        "confidence_boost": 0.25,
    },
    {
        "name": "Tesis / Proyecto",
        "keywords": ["tesis", "thesis", "proyecto final", "trabajo terminal", "dissertation"],
        "folder": "Estudios",
        "subfolder": "Tesis_y_proyectos",
        "confidence_boost": 0.2,
    },
    {
        "name": "Apuntes / Notas",
        "keywords": ["apuntes", "notas", "notes", "resumen", "summary", "clase", "lecture"],
        "folder": "Estudios",
        "subfolder": "Apuntes",
        "confidence_boost": 0.15,
    },
    {
        "name": "Libro / Material de estudio",
        "keywords": ["libro", "book", "ebook", "manual", "guia", "guía", "tutorial"],
        "folder": "Estudios",
        "subfolder": "Libros_y_manuales",
        "confidence_boost": 0.15,
    },

    # --- TRABAJO ---
    {
        "name": "Contrato laboral",
        "keywords": ["contrato", "contract", "agreement", "acuerdo", "laboral", "empleo",
                     "employment", "oferta", "offer letter"],
        "folder": "Trabajo",
        "subfolder": "Contratos",
        "confidence_boost": 0.3,
    },
    {
        "name": "Nómina / Recibo de pago",
        "keywords": ["nomina", "nómina", "payroll", "recibo", "pago", "salario", "payslip",
                     "payment", "sueldo"],
        "folder": "Trabajo",
        "subfolder": "Nominas",
        "confidence_boost": 0.25,
    },
    {
        "name": "Presentación de trabajo",
        "keywords": ["presentacion", "presentación", "presentation", "pitch", "propuesta",
                     "proposal", "reporte", "report", "informe"],
        "folder": "Trabajo",
        "subfolder": "Presentaciones_e_informes",
        "confidence_boost": 0.15,
        "file_types": [".pptx", ".ppt", ".key", ".pdf"],
    },
    {
        "name": "Proyecto de trabajo",
        "keywords": ["proyecto", "project", "sprint", "deliverable", "entregable"],
        "folder": "Trabajo",
        "subfolder": "Proyectos",
        "confidence_boost": 0.15,
    },

    # --- FINANZAS Y TRÁMITES ---
    {
        "name": "Factura",
        "keywords": ["factura", "invoice", "cfdi", "recibo fiscal", "comprobante fiscal"],
        "folder": "Finanzas_y_tramites",
        "subfolder": "Facturas",
        "confidence_boost": 0.3,
    },
    {
        "name": "Estado de cuenta",
        "keywords": ["estado de cuenta", "account statement", "bank statement", "extracto",
                     "movimientos", "bancario"],
        "folder": "Finanzas_y_tramites",
        "subfolder": "Estados_de_cuenta",
        "confidence_boost": 0.25,
    },
    {
        "name": "Impuestos / SAT",
        "keywords": ["sat", "impuesto", "tax", "isr", "iva", "declaracion", "declaración",
                     "fiscal", "rfc", "constancia fiscal"],
        "folder": "Finanzas_y_tramites",
        "subfolder": "Impuestos",
        "confidence_boost": 0.3,
    },
    {
        "name": "Identificación oficial",
        "keywords": ["ine", "pasaporte", "passport", "visa", "licencia", "license",
                     "identificacion", "identificación", "id card", "cedula", "cédula"],
        "folder": "Finanzas_y_tramites",
        "subfolder": "Identificaciones",
        "confidence_boost": 0.3,
    },
    {
        "name": "Comprobante de domicilio",
        "keywords": ["comprobante de domicilio", "proof of address", "luz", "agua", "gas",
                     "telefono", "teléfono", "internet", "cfe", "recibo de"],
        "folder": "Finanzas_y_tramites",
        "subfolder": "Comprobantes_domicilio",
        "confidence_boost": 0.25,
    },
    {
        "name": "Seguro",
        "keywords": ["seguro", "insurance", "poliza", "póliza", "cobertura", "aseguradora"],
        "folder": "Finanzas_y_tramites",
        "subfolder": "Seguros",
        "confidence_boost": 0.25,
    },
    {
        "name": "Trámite general",
        "keywords": ["tramite", "trámite", "solicitud", "application", "formato", "form"],
        "folder": "Finanzas_y_tramites",
        "subfolder": "Tramites_generales",
        "confidence_boost": 0.1,
    },

    # --- VIAJES ---
    {
        "name": "Boleto de avión",
        "keywords": ["vuelo", "flight", "boarding", "aeropuerto", "airport", "itinerario",
                     "itinerary", "airline", "aerolinea", "aerolínea", "boleto"],
        "folder": "Viajes",
        "subfolder": "Vuelos",
        "confidence_boost": 0.3,
    },
    {
        "name": "Reservación de hotel",
        "keywords": ["hotel", "reservacion", "reservación", "booking", "hospedaje",
                     "airbnb", "hostel", "alojamiento", "accommodation"],
        "folder": "Viajes",
        "subfolder": "Hospedaje",
        "confidence_boost": 0.25,
    },
    {
        "name": "Fotos de viaje",
        "keywords": ["viaje", "trip", "vacation", "vacaciones", "turismo", "tour"],
        "folder": "Viajes",
        "subfolder": "Fotos_y_recuerdos",
        "confidence_boost": 0.15,
        "file_types": [".jpg", ".jpeg", ".png", ".heic", ".mov", ".mp4"],
    },

    # --- OTROS ---
    {
        "name": "Captura de pantalla",
        "keywords": ["screenshot", "captura", "screen shot", "pantalla"],
        "folder": "Otros",
        "subfolder": "Capturas_de_pantalla",
        "confidence_boost": 0.2,
    },
    {
        "name": "Imagen descargada",
        "keywords": ["image", "imagen", "photo", "pic", "download"],
        "folder": "Otros",
        "subfolder": "Imagenes",
        "confidence_boost": 0.05,
        "file_types": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"],
    },
    {
        "name": "Documento descargado",
        "keywords": ["document", "documento", "doc", "file"],
        "folder": "Otros",
        "subfolder": "Documentos_varios",
        "confidence_boost": 0.05,
        "file_types": [".pdf", ".doc", ".docx", ".txt", ".rtf"],
    },
]

# =============================================================================
# UMBRALES DE CONFIANZA
# =============================================================================
CONFIDENCE_THRESHOLDS = {
    "high": 0.7,      # >= 0.7 = Alta confianza
    "medium": 0.4,    # >= 0.4 = Media confianza
    "low": 0.0,       # < 0.4 = Baja confianza -> 00_Pendiente_Revisar
}

# =============================================================================
# CONFIGURACIÓN DE OCR
# =============================================================================
OCR_CONFIG = {
    "enabled": True,  # Intentar usar OCR si está disponible
    "languages": "spa+eng",  # Idiomas para Tesseract
    "max_file_size_mb": 10,  # No procesar imágenes mayores a este tamaño
}

# =============================================================================
# CONFIGURACIÓN DE PDF
# =============================================================================
PDF_CONFIG = {
    "max_pages_to_read": 5,  # Leer máximo N páginas para clasificar
    "max_chars_extract": 2000,  # Máximo de caracteres a extraer
}

# =============================================================================
# GUI CONFIGURACIÓN
# =============================================================================
GUI_CONFIG = {
    "window_title": "Downloads Organizer",
    "window_size": "1000x700",
    "font_family": "SF Pro Display",
    "font_size": 12,
    "preview_max_chars": 500,
}
