#!/usr/bin/env python3
"""
Downloads Organizer - Streamlit App
"""
import streamlit as st
from pathlib import Path
from send2trash import send2trash
import base64
import anthropic

from config import DEFAULT_DOWNLOADS
from organizer import DownloadsOrganizer

st.set_page_config(page_title="Downloads Organizer", layout="wide")

# CSS para compactar el layout y evitar scroll
st.markdown("""
<style>
    .block-container {padding-top: 1rem; padding-bottom: 0rem;}
    h1 {margin-bottom: 0.5rem !important; font-size: 1.8rem !important;}
    h3 {margin: 0 !important; font-size: 1rem !important;}
    .stProgress {margin-bottom: 0.5rem !important;}
    .stImage {margin-bottom: 0 !important;}
    .stTextArea {margin-bottom: 0 !important;}
    div[data-testid="stVerticalBlock"] > div {gap: 0.3rem !important;}
    .stButton button {padding: 0.3rem 0.5rem !important; font-size: 0.85rem !important;}
    .stSelectbox, .stTextInput {margin-bottom: 0 !important;}
    div[data-testid="column"] {padding: 0.3rem !important;}
</style>
""", unsafe_allow_html=True)

# Función para analizar imagen con Claude
def analyze_image_with_claude(image_path: str, api_key: str) -> tuple:
    """Analiza una imagen con Claude Vision. Retorna (descripcion, categoria, razon)."""
    try:
        with open(image_path, "rb") as f:
            image_data = base64.standard_b64encode(f.read()).decode("utf-8")

        ext = Path(image_path).suffix.lower()
        media_types = {
            '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
            '.png': 'image/png', '.gif': 'image/gif', '.webp': 'image/webp'
        }
        media_type = media_types.get(ext, 'image/jpeg')

        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=250,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": image_data}},
                    {"type": "text", "text": "Analiza esta imagen. Responde SOLO: DESCRIPCION: (3 palabras) | CATEGORIA: xxx | RAZON: (5 palabras max). REGLA IMPORTANTE: Clasifica por el TEMA principal, NO por el tipo de documento. Ejemplos: licencia de conducir, titulo de auto, seguro vehicular, fotos de autos/motos = Auto. Factura de restaurante, foto de comida = Comida. Pasaporte, boarding pass = Viajes. Categorias: Auto, Memes, Capturas, Fotos, Recibos, Documentos, Trabajo, Arte, Comida, Viajes, Mascotas, Screenshots, Otros."}
                ],
            }],
        )
        result = message.content[0].text.replace('\u2028', ' ').replace('\u2029', ' ')
        result = result.encode('ascii', 'ignore').decode('ascii')

        descripcion = ""
        categoria = "Otros"
        razon = ""

        if "DESCRIPCION:" in result and "CATEGORIA:" in result:
            parts = result.split("|")
            if len(parts) >= 1 and "DESCRIPCION:" in parts[0]:
                descripcion = parts[0].split("DESCRIPCION:")[1].strip()
            if len(parts) >= 2 and "CATEGORIA:" in parts[1]:
                cat = parts[1].split("CATEGORIA:")[1].strip().replace(".", "").replace(",", "").strip()
                if cat:
                    categoria = cat
            if len(parts) >= 3 and "RAZON:" in parts[2]:
                razon = parts[2].split("RAZON:")[1].strip()
        else:
            descripcion = f"Respuesta IA: {result[:50]}"
            razon = "Formato no reconocido"

        return descripcion, categoria, razon
    except Exception as e:
        return f"Error API: {str(e)[:30]}", "Otros", "Fallo de API"

# Inicializar estado
if 'organizer' not in st.session_state:
    st.session_state.organizer = None
if 'classifications' not in st.session_state:
    st.session_state.classifications = []
if 'index' not in st.session_state:
    st.session_state.index = 0
if 'scanned' not in st.session_state:
    st.session_state.scanned = False
if 'api_key' not in st.session_state:
    st.session_state.api_key = None
if 'ai_descriptions' not in st.session_state:
    st.session_state.ai_descriptions = {}
if 'folder_clean' not in st.session_state:
    st.session_state.folder_clean = False

# SIDEBAR - Configuración
with st.sidebar:
    st.header("Configuracion")
    folder_path = st.text_input("Carpeta:", value=str(DEFAULT_DOWNLOADS))
    dry_run = st.checkbox("Dry Run (simular)", value=True)

    st.divider()
    api_key = st.text_input("API Key Anthropic:", type="password")
    if api_key:
        st.session_state.api_key = api_key
        st.success("IA activa")

    st.divider()
    if st.button("ESCANEAR", type="primary", use_container_width=True):
        path = Path(folder_path)
        if not path.exists():
            st.error("Carpeta no existe")
        else:
            st.session_state.scanning = True
            st.rerun()

# Proceso de escaneo (separado para mostrar progreso)
if st.session_state.get('scanning'):
    path = Path(folder_path)
    organizer = DownloadsOrganizer(path)
    organizer.ensure_base_folders()
    files = organizer.scan_files()

    if not files:
        st.session_state.scanning = False
        st.session_state.folder_clean = True
        st.rerun()
    else:
        progress_bar = st.progress(0, text="Escaneando archivos...")
        classifications = []

        for i, file_info in enumerate(files):
            progress_bar.progress((i + 1) / len(files), text=f"Escaneando {file_info.name}...")
            # Clasificación rápida por reglas (IA se hace después, una por una)
            result = organizer.classify_file(file_info)
            classifications.append(result)

        st.session_state.organizer = organizer
        st.session_state.classifications = classifications
        st.session_state.ai_descriptions = {}
        st.session_state.index = 0
        st.session_state.scanned = True
        st.session_state.scanning = False
        st.rerun()

# MAIN - Mostrar archivo actual
st.title("Downloads Organizer")

# Mostrar si la carpeta está ordenada
if st.session_state.folder_clean:
    st.success("Tu carpeta de Downloads esta ordenada. No hay archivos sueltos para organizar.")
    st.balloons()
    if st.button("Escanear de nuevo"):
        st.session_state.folder_clean = False
        st.rerun()

elif st.session_state.scanned and st.session_state.classifications:
    total = len(st.session_state.classifications)
    current = st.session_state.index

    if current < total:
        c = st.session_state.classifications[current]
        organizer = st.session_state.organizer
        p = organizer.get_file_preview(c)
        image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp']
        is_image = c.file_info.extension.lower() in image_extensions

        # Analizar imagen con IA si aún no se ha hecho
        if is_image and st.session_state.api_key and c.file_info.name not in st.session_state.ai_descriptions:
            with st.spinner("Analizando imagen con IA..."):
                desc, cat, razon = analyze_image_with_claude(str(c.file_info.path), st.session_state.api_key)
                st.session_state.ai_descriptions[c.file_info.name] = {"desc": desc, "razon": razon}
                # Actualizar clasificación con resultado de IA
                c.destination_folder = cat
                c.subfolder = ""
                c.full_destination = organizer.downloads_path / cat
                c.confidence_level = "IA"
                c.matched_rule = "Análisis IA"

        # Barra de progreso
        st.progress(current / total, text=f"Archivo {current + 1} de {total}")

        # Layout compacto: 3 columnas
        col_img, col_info, col_actions = st.columns([1.5, 2, 1])

        with col_img:
            if is_image:
                try:
                    st.image(str(c.file_info.path), width=200)
                except:
                    st.warning("No se pudo cargar")
            elif p['has_text']:
                st.text_area("Preview", p['extracted_text'][:300], height=150, disabled=True)
            else:
                st.info(f"Tipo: {c.file_info.extension}")

        with col_info:
            st.markdown(f"**{c.file_info.name[:50]}**")
            ai_info = st.session_state.ai_descriptions.get(c.file_info.name)
            if ai_info and isinstance(ai_info, dict) and ai_info.get("desc"):
                desc = ai_info['desc']
                razon = ai_info.get("razon", "")
                if desc.startswith("Error"):
                    st.error(f"{desc}")
                else:
                    st.caption(f"{desc} → {razon}" if razon else desc)
            dest = c.destination_folder + (f"/{c.subfolder}" if c.subfolder else "")
            st.markdown(f"<p style='font-size: 1.3em; margin: 0.5em 0;'>Destino: <span style='background-color: #4CAF50; color: white; padding: 4px 12px; border-radius: 6px; font-weight: bold;'>{dest}</span></p>", unsafe_allow_html=True)

            folders = organizer.get_available_folders()
            col_dest, col_sub = st.columns(2)
            with col_dest:
                new_dest = st.selectbox("Destino", ["(mantener)"] + folders, key="dest", label_visibility="collapsed")
            with col_sub:
                new_subfolder = st.text_input("Sub", key="sub", placeholder="Subcarpeta", label_visibility="collapsed")

        with col_actions:
            if st.button("Aprobar", use_container_width=True, type="primary"):
                if new_dest != "(mantener)":
                    organizer.update_destination(c, new_dest, new_subfolder)
                organizer.move_file(c, dry_run=dry_run)
                st.toast(f"{'[DRY] ' if dry_run else ''}Movido: {c.file_info.name}")
                st.session_state.index += 1
                st.rerun()

            if st.button("Saltar", use_container_width=True):
                st.session_state.index += 1
                st.rerun()

            if st.button("Papelera", use_container_width=True):
                if not dry_run:
                    try:
                        send2trash(str(c.file_info.path))
                    except Exception as e:
                        st.error(str(e))
                st.toast(f"{'[DRY] ' if dry_run else ''}Papelera: {c.file_info.name}")
                st.session_state.index += 1
                st.rerun()

            if st.button("Reiniciar", use_container_width=True):
                st.session_state.scanned = False
                st.session_state.classifications = []
                st.session_state.index = 0
                st.session_state.ai_descriptions = {}
                st.session_state.folder_clean = False
                st.rerun()

    else:
        st.success(f"✅ Revision completada ({'DRY RUN' if dry_run else 'Ejecutado'})")
        if st.button("Nueva revision"):
            st.session_state.scanned = False
            st.session_state.classifications = []
            st.session_state.index = 0
            st.session_state.ai_descriptions = {}
            st.session_state.folder_clean = False
            st.rerun()

else:
    st.info("Configura la carpeta en el sidebar y presiona ESCANEAR")
