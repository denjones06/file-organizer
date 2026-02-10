"""
Lógica de clasificación y organización de archivos.
"""
import os
import re
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
import logging

from config import (
    CLASSIFICATION_RULES,
    TEMP_EXTENSIONS,
    IGNORED_FILES,
    BASE_FOLDERS,
    CONFIDENCE_THRESHOLDS,
    PDF_CONFIG,
    OCR_CONFIG,
    LOG_FILE,
)

# =============================================================================
# CONFIGURACIÓN DE LOGGING
# =============================================================================
_log_fallback = None
_handlers = [logging.StreamHandler()]
try:
    _handlers.insert(0, logging.FileHandler(LOG_FILE, encoding='utf-8'))
except Exception:
    try:
        _log_fallback = Path(__file__).resolve().parent / "Downloads_Organizer_Log.txt"
        _handlers.insert(0, logging.FileHandler(_log_fallback, encoding='utf-8'))
    except Exception:
        _log_fallback = None

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=_handlers
)
logger = logging.getLogger(__name__)
if _log_fallback:
    logger.warning(f"No se pudo escribir en {LOG_FILE}. Usando log en {_log_fallback}.")

# =============================================================================
# VERIFICACIÓN DE DEPENDENCIAS OPCIONALES
# =============================================================================
PDF_AVAILABLE = False
OCR_AVAILABLE = False

try:
    import pypdf
    PDF_AVAILABLE = True
except ImportError:
    try:
        import PyPDF2 as pypdf
        PDF_AVAILABLE = True
    except ImportError:
        logger.warning("pypdf no está instalado. Extracción de texto PDF deshabilitada.")

try:
    from PIL import Image
    import pytesseract
    # Verificar que tesseract está instalado
    pytesseract.get_tesseract_version()
    OCR_AVAILABLE = True
except Exception as e:
    logger.warning(f"OCR no disponible: {e}")


# =============================================================================
# DATACLASSES
# =============================================================================
@dataclass
class FileInfo:
    """Información de un archivo."""
    path: Path
    name: str
    extension: str
    size: int
    created: datetime
    modified: datetime
    extracted_text: str = ""
    metadata: Dict = field(default_factory=dict)


@dataclass
class ClassificationResult:
    """Resultado de clasificación de un archivo."""
    file_info: FileInfo
    destination_folder: str
    subfolder: str
    confidence: float
    confidence_level: str  # "Alta", "Media", "Baja"
    matched_rule: str
    reasons: List[str]
    full_destination: Path = None

    def __post_init__(self):
        if self.full_destination is None:
            self.full_destination = Path(self.destination_folder) / self.subfolder


# =============================================================================
# CLASE PRINCIPAL: DownloadsOrganizer
# =============================================================================
class DownloadsOrganizer:
    """Organizador de la carpeta Downloads."""

    def __init__(self, downloads_path: Path):
        self.downloads_path = Path(downloads_path)
        self.files: List[FileInfo] = []
        self.classifications: List[ClassificationResult] = []
        self.ocr_available = OCR_AVAILABLE
        self.pdf_available = PDF_AVAILABLE

    def ensure_base_folders(self) -> None:
        """Crea las carpetas base si no existen."""
        for folder in BASE_FOLDERS:
            folder_path = self.downloads_path / folder
            folder_path.mkdir(exist_ok=True)
            logger.info(f"Carpeta asegurada: {folder_path}")

    def scan_files(self) -> List[FileInfo]:
        """Escanea archivos en Downloads (no recursivo, ignora carpetas)."""
        self.files = []

        for item in self.downloads_path.iterdir():
            # Ignorar carpetas
            if item.is_dir():
                continue

            # Ignorar archivos de sistema
            if item.name in IGNORED_FILES:
                continue

            # Ignorar archivos temporales
            if item.suffix.lower() in TEMP_EXTENSIONS:
                logger.info(f"Ignorando archivo temporal: {item.name}")
                continue

            try:
                stat = item.stat()
                file_info = FileInfo(
                    path=item,
                    name=item.name,
                    extension=item.suffix.lower(),
                    size=stat.st_size,
                    created=datetime.fromtimestamp(stat.st_birthtime),
                    modified=datetime.fromtimestamp(stat.st_mtime),
                )
                self.files.append(file_info)
            except Exception as e:
                logger.error(f"Error al leer {item}: {e}")

        logger.info(f"Escaneados {len(self.files)} archivos")
        return self.files

    def extract_text_from_pdf(self, file_path: Path) -> str:
        """Extrae texto de un PDF."""
        if not PDF_AVAILABLE:
            return ""

        try:
            text = ""
            with open(file_path, 'rb') as f:
                reader = pypdf.PdfReader(f)
                max_pages = min(len(reader.pages), PDF_CONFIG['max_pages_to_read'])

                for i in range(max_pages):
                    page_text = reader.pages[i].extract_text() or ""
                    text += page_text + "\n"

                    if len(text) >= PDF_CONFIG['max_chars_extract']:
                        break

            return text[:PDF_CONFIG['max_chars_extract']]
        except Exception as e:
            logger.warning(f"Error extrayendo texto de PDF {file_path}: {e}")
            return ""

    def extract_text_from_image(self, file_path: Path) -> str:
        """Extrae texto de una imagen usando OCR."""
        if not OCR_AVAILABLE:
            return ""

        # Verificar tamaño del archivo
        size_mb = file_path.stat().st_size / (1024 * 1024)
        if size_mb > OCR_CONFIG['max_file_size_mb']:
            logger.info(f"Imagen muy grande para OCR: {file_path}")
            return ""

        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(
                image,
                lang=OCR_CONFIG['languages']
            )
            return text.strip()
        except Exception as e:
            logger.warning(f"Error en OCR para {file_path}: {e}")
            return ""

    def get_image_metadata(self, file_path: Path) -> Dict:
        """Obtiene metadata de una imagen."""
        metadata = {}
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS

            with Image.open(file_path) as img:
                metadata['format'] = img.format
                metadata['size'] = img.size
                metadata['mode'] = img.mode

                # Extraer EXIF si existe
                exif = img._getexif()
                if exif:
                    for tag_id, value in exif.items():
                        tag = TAGS.get(tag_id, tag_id)
                        if isinstance(value, bytes):
                            continue
                        metadata[tag] = str(value)[:100]
        except Exception as e:
            logger.debug(f"No se pudo obtener metadata de {file_path}: {e}")

        return metadata

    def extract_content(self, file_info: FileInfo) -> None:
        """Extrae contenido/texto del archivo según su tipo."""
        ext = file_info.extension.lower()

        if ext == '.pdf':
            file_info.extracted_text = self.extract_text_from_pdf(file_info.path)

        elif ext in ['.jpg', '.jpeg', '.png', '.heic', '.tiff', '.bmp']:
            file_info.extracted_text = self.extract_text_from_image(file_info.path)
            file_info.metadata = self.get_image_metadata(file_info.path)

    def calculate_match_score(self, file_info: FileInfo, rule: Dict) -> Tuple[float, List[str]]:
        """Calcula el score de coincidencia entre un archivo y una regla."""
        score = 0.0
        reasons = []

        # Normalizar texto para búsqueda
        filename_lower = file_info.name.lower()
        content_lower = file_info.extracted_text.lower() if file_info.extracted_text else ""

        # Verificar tipo de archivo si la regla lo especifica
        if 'file_types' in rule:
            if file_info.extension.lower() not in rule['file_types']:
                return 0.0, []

        # Buscar keywords en nombre del archivo
        for keyword in rule['keywords']:
            keyword_lower = keyword.lower()

            # Match en nombre del archivo (mayor peso)
            if keyword_lower in filename_lower:
                score += 0.4
                reasons.append(f"Nombre contiene '{keyword}'")

            # Match en contenido extraído
            if keyword_lower in content_lower:
                # Contar ocurrencias para dar más peso
                count = content_lower.count(keyword_lower)
                content_score = min(0.3, 0.1 * count)
                score += content_score
                reasons.append(f"Contenido contiene '{keyword}' ({count}x)")

        # Aplicar boost de la regla
        if score > 0:
            score += rule.get('confidence_boost', 0)

        # Normalizar score a máximo 1.0
        score = min(1.0, score)

        return score, reasons

    def classify_file(self, file_info: FileInfo) -> ClassificationResult:
        """Clasifica un archivo según las reglas definidas."""
        # Primero extraer contenido
        self.extract_content(file_info)

        best_score = 0.0
        best_rule = None
        best_reasons = []

        # Evaluar todas las reglas
        for rule in CLASSIFICATION_RULES:
            score, reasons = self.calculate_match_score(file_info, rule)

            if score > best_score:
                best_score = score
                best_rule = rule
                best_reasons = reasons

        # Determinar nivel de confianza
        if best_score >= CONFIDENCE_THRESHOLDS['high']:
            confidence_level = "Alta"
        elif best_score >= CONFIDENCE_THRESHOLDS['medium']:
            confidence_level = "Media"
        else:
            confidence_level = "Baja"

        # Si la confianza es baja, enviar a Pendiente_Revisar
        if confidence_level == "Baja" or best_rule is None:
            destination_folder = "00_Pendiente_Revisar"
            subfolder = ""
            matched_rule = "Sin coincidencia clara"
            if not best_reasons:
                best_reasons = ["No se encontraron coincidencias con las reglas definidas"]
        else:
            destination_folder = best_rule['folder']
            subfolder = best_rule.get('subfolder', '')
            matched_rule = best_rule['name']

        # Crear resultado
        full_dest = self.downloads_path / destination_folder
        if subfolder:
            full_dest = full_dest / subfolder

        return ClassificationResult(
            file_info=file_info,
            destination_folder=destination_folder,
            subfolder=subfolder,
            confidence=best_score,
            confidence_level=confidence_level,
            matched_rule=matched_rule,
            reasons=best_reasons,
            full_destination=full_dest,
        )

    def classify_all_files(self) -> List[ClassificationResult]:
        """Clasifica todos los archivos escaneados."""
        self.classifications = []

        for file_info in self.files:
            result = self.classify_file(file_info)
            self.classifications.append(result)
            logger.info(
                f"Clasificado: {file_info.name} -> {result.destination_folder}/{result.subfolder} "
                f"(Confianza: {result.confidence_level})"
            )

        return self.classifications

    def move_file(self, classification: ClassificationResult, dry_run: bool = False) -> Tuple[bool, str]:
        """
        Mueve un archivo a su destino.

        Returns:
            Tuple[bool, str]: (éxito, mensaje)
        """
        source = classification.file_info.path
        dest_folder = classification.full_destination

        # Asegurar que existe la carpeta destino
        if not dry_run:
            dest_folder.mkdir(parents=True, exist_ok=True)

        # Generar nombre de destino (evitar sobrescribir)
        dest_file = dest_folder / source.name

        if dest_file.exists():
            # Agregar timestamp para evitar sobrescribir
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            stem = source.stem
            suffix = source.suffix
            dest_file = dest_folder / f"{stem}_{timestamp}{suffix}"

        if dry_run:
            msg = f"[DRY RUN] Movería: {source.name} -> {dest_file.relative_to(self.downloads_path)}"
            logger.info(msg)
            return True, msg

        try:
            shutil.move(str(source), str(dest_file))
            msg = f"Movido: {source.name} -> {dest_file.relative_to(self.downloads_path)}"
            logger.info(msg)
            return True, msg
        except Exception as e:
            msg = f"Error moviendo {source.name}: {e}"
            logger.error(msg)
            return False, msg

    def get_file_preview(self, classification: ClassificationResult) -> Dict:
        """Genera información de preview para un archivo."""
        file_info = classification.file_info
        preview = {
            'name': file_info.name,
            'size': self._format_size(file_info.size),
            'created': file_info.created.strftime("%Y-%m-%d %H:%M"),
            'modified': file_info.modified.strftime("%Y-%m-%d %H:%M"),
            'extension': file_info.extension,
            'extracted_text': file_info.extracted_text[:500] if file_info.extracted_text else "",
            'metadata': file_info.metadata,
            'has_text': bool(file_info.extracted_text),
            'has_metadata': bool(file_info.metadata),
        }
        return preview

    def _format_size(self, size: int) -> str:
        """Formatea el tamaño del archivo."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def update_destination(self, classification: ClassificationResult,
                           new_folder: str, new_subfolder: str = "") -> None:
        """Actualiza el destino de una clasificación."""
        classification.destination_folder = new_folder
        classification.subfolder = new_subfolder
        classification.full_destination = self.downloads_path / new_folder
        if new_subfolder:
            classification.full_destination = classification.full_destination / new_subfolder
        classification.matched_rule = "Modificado manualmente"
        classification.confidence_level = "Manual"

    def get_available_folders(self) -> List[str]:
        """Retorna lista de carpetas disponibles."""
        folders = list(BASE_FOLDERS)

        # Agregar subcarpetas existentes
        for base in BASE_FOLDERS:
            base_path = self.downloads_path / base
            if base_path.exists():
                for sub in base_path.iterdir():
                    if sub.is_dir():
                        folders.append(f"{base}/{sub.name}")

        return sorted(folders)
