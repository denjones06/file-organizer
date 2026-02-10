#!/usr/bin/env python3
"""
Downloads Organizer - GUI Principal (versión simplificada)
"""
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from tkinter.ttk import Progressbar
from pathlib import Path
import threading

from config import DEFAULT_DOWNLOADS
from organizer import DownloadsOrganizer

# Variables globales
organizer = None
classifications = []
index = 0
labels = {}

def browse():
    folder = filedialog.askdirectory(initialdir=path_var.get())
    if folder:
        path_var.set(folder)

def scan():
    scan_btn.config(state='disabled')
    status_lbl.config(text="Escaneando...")
    progress['value'] = 0
    threading.Thread(target=scan_thread, daemon=True).start()

def scan_thread():
    global organizer, classifications, index
    try:
        path = Path(path_var.get())
        if not path.exists():
            root.after(0, lambda: messagebox.showerror("Error", "Carpeta no existe"))
            root.after(0, lambda: scan_btn.config(state='normal'))
            return

        organizer = DownloadsOrganizer(path)
        organizer.ensure_base_folders()
        files = organizer.scan_files()

        if not files:
            root.after(0, lambda: messagebox.showinfo("Info", "No hay archivos"))
            root.after(0, lambda: scan_btn.config(state='normal'))
            root.after(0, lambda: status_lbl.config(text="Sin archivos"))
            return

        total = len(files)
        for i, f in enumerate(files):
            root.after(0, lambda p=(i+1)/total*100: progress.configure(value=p))
            organizer.classify_file(f)

        classifications = organizer.classifications
        index = 0
        root.after(0, scan_done)

    except Exception as e:
        root.after(0, lambda: messagebox.showerror("Error", str(e)))
        root.after(0, lambda: scan_btn.config(state='normal'))

def scan_done():
    n = len(classifications)
    status_lbl.config(text=f"Encontrados: {n} archivos")
    progress['value'] = 100
    scan_btn.config(state='normal')
    if n > 0:
        for btn in action_btns:
            btn.config(state='normal')
        show_file()

def show_file():
    global index
    if index >= len(classifications):
        finish()
        return

    c = classifications[index]
    p = organizer.get_file_preview(c)

    labels['name'].config(text=c.file_info.name)
    labels['size'].config(text=p['size'])
    labels['date'].config(text=p['modified'])

    dest = c.destination_folder
    if c.subfolder:
        dest += f"/{c.subfolder}"
    labels['dest'].config(text=dest)

    labels['conf'].config(text=f"{c.confidence_level} ({c.confidence:.0%})")
    labels['rule'].config(text=c.matched_rule)

    reasons_txt.config(state='normal')
    reasons_txt.delete(1.0, 'end')
    for r in c.reasons:
        reasons_txt.insert('end', f"* {r}\n")
    reasons_txt.config(state='disabled')

    preview_txt.config(state='normal')
    preview_txt.delete(1.0, 'end')
    if p['has_text']:
        preview_txt.insert('end', p['extracted_text'][:500])
    else:
        preview_txt.insert('end', "(Sin preview)")
    preview_txt.config(state='disabled')

    progress_lbl.config(text=f"Archivo {index + 1} de {len(classifications)}")

def approve():
    global index
    if index >= len(classifications):
        return
    c = classifications[index]
    organizer.move_file(c, dry_run=dry_run.get())
    prefix = "[DRY RUN] " if dry_run.get() else ""
    status_lbl.config(text=f"{prefix}Movido: {c.file_info.name}")
    index += 1
    show_file()

def skip():
    global index
    if index >= len(classifications):
        return
    status_lbl.config(text=f"Saltado: {classifications[index].file_info.name}")
    index += 1
    show_file()

def change_dest():
    if index >= len(classifications):
        return
    c = classifications[index]

    dlg = tk.Toplevel(root)
    dlg.title("Cambiar Destino")
    dlg.geometry("350x400")

    tk.Label(dlg, text="Selecciona destino:", font=('Arial', 12, 'bold')).pack(pady=10)

    folders = organizer.get_available_folders()
    lb = tk.Listbox(dlg, height=12)
    for f in folders:
        lb.insert('end', f)
    lb.pack(fill='both', expand=True, padx=15, pady=5)

    row = tk.Frame(dlg)
    row.pack(fill='x', padx=15, pady=5)
    tk.Label(row, text="Subcarpeta:").pack(side='left')
    sub_entry = tk.Entry(row, width=20)
    sub_entry.pack(side='left', padx=5)

    def apply_change():
        sel = lb.curselection()
        if not sel:
            return
        s = lb.get(sel[0])
        folder, subfolder = (s.split("/", 1) + [""])[:2] if "/" in s else (s, "")
        new_sub = sub_entry.get().strip()
        if new_sub:
            subfolder = new_sub if not subfolder else f"{subfolder}/{new_sub}"
        organizer.update_destination(c, folder, subfolder)
        show_file()
        dlg.destroy()

    tk.Button(dlg, text="Aplicar", command=apply_change).pack(pady=15)

def detail():
    if index >= len(classifications):
        return
    c = classifications[index]
    f = c.file_info

    dlg = tk.Toplevel(root)
    dlg.title(f"Detalle: {f.name}")
    dlg.geometry("600x450")

    txt = scrolledtext.ScrolledText(dlg, wrap='word')
    txt.pack(fill='both', expand=True, padx=15, pady=15)

    content = f"""ARCHIVO: {f.name}
RUTA: {f.path}
EXTENSION: {f.extension}
TAMANO: {organizer._format_size(f.size)}
CREADO: {f.created}
MODIFICADO: {f.modified}

DESTINO: {c.destination_folder}/{c.subfolder}
CONFIANZA: {c.confidence_level} ({c.confidence:.0%})
REGLA: {c.matched_rule}

MOTIVOS:
"""
    for r in c.reasons:
        content += f"  * {r}\n"

    if f.extracted_text:
        content += f"\nCONTENIDO EXTRAIDO:\n{f.extracted_text[:1000]}"

    txt.insert('end', content)
    txt.config(state='disabled')

    tk.Button(dlg, text="Cerrar", command=dlg.destroy).pack(pady=10)

def finish():
    for btn in action_btns:
        btn.config(state='disabled')
    for k in labels:
        labels[k].config(text="-")
    reasons_txt.config(state='normal')
    reasons_txt.delete(1.0, 'end')
    reasons_txt.config(state='disabled')
    preview_txt.config(state='normal')
    preview_txt.delete(1.0, 'end')
    preview_txt.config(state='disabled')
    progress_lbl.config(text="")

    mode = "DRY RUN" if dry_run.get() else "Ejecucion"
    messagebox.showinfo("Completado", f"Revision completada ({mode})")
    status_lbl.config(text="Completado")


# ============ CREAR INTERFAZ ============
root = tk.Tk()
root.title("Downloads Organizer")
root.geometry("900x750")

dry_run = tk.BooleanVar(value=True)
path_var = tk.StringVar(value=str(DEFAULT_DOWNLOADS))

# CONFIGURACION
tk.Label(root, text="CONFIGURACION", font=('Arial', 14, 'bold')).pack(anchor='w', padx=20, pady=(15,5))

frame1 = tk.Frame(root)
frame1.pack(fill='x', padx=20, pady=5)
tk.Label(frame1, text="Carpeta:").pack(side='left')
tk.Entry(frame1, textvariable=path_var, width=50).pack(side='left', padx=10)
tk.Button(frame1, text="Explorar", command=browse).pack(side='left')

frame2 = tk.Frame(root)
frame2.pack(fill='x', padx=20, pady=5)
tk.Checkbutton(frame2, text="Modo Dry Run (simular sin mover)", variable=dry_run).pack(side='left')

scan_btn = tk.Button(root, text="ESCANEAR DESCARGAS", command=scan, font=('Arial', 12, 'bold'))
scan_btn.pack(pady=15)

# ESTADO
tk.Label(root, text="ESTADO", font=('Arial', 14, 'bold')).pack(anchor='w', padx=20, pady=(10,5))

status_lbl = tk.Label(root, text="Listo para escanear", anchor='w')
status_lbl.pack(fill='x', padx=20)

progress = Progressbar(root, mode='determinate', length=500)
progress.pack(padx=20, pady=5)

frame_deps = tk.Frame(root)
frame_deps.pack(fill='x', padx=20)
pdf_lbl = tk.Label(frame_deps, text="")
pdf_lbl.pack(side='left', padx=(0,20))
ocr_lbl = tk.Label(frame_deps, text="")
ocr_lbl.pack(side='left')

# Check deps
try:
    import pypdf
    pdf_lbl.config(text="PDF: OK", fg='green')
except:
    pdf_lbl.config(text="PDF: No", fg='red')

try:
    import pytesseract
    pytesseract.get_tesseract_version()
    ocr_lbl.config(text="OCR: OK", fg='green')
except:
    ocr_lbl.config(text="OCR: No (opcional)", fg='orange')

# ARCHIVO ACTUAL
tk.Label(root, text="ARCHIVO ACTUAL", font=('Arial', 14, 'bold')).pack(anchor='w', padx=20, pady=(15,5))

info_frame = tk.Frame(root)
info_frame.pack(fill='x', padx=20, pady=5)

fields = [("Archivo:", "name"), ("Tamano:", "size"), ("Fecha:", "date"),
          ("Destino:", "dest"), ("Confianza:", "conf"), ("Regla:", "rule")]

for i, (txt, key) in enumerate(fields):
    tk.Label(info_frame, text=txt, font=('Arial', 10, 'bold')).grid(row=i, column=0, sticky='w', pady=1)
    labels[key] = tk.Label(info_frame, text="-")
    labels[key].grid(row=i, column=1, sticky='w', padx=10, pady=1)

# Motivos
tk.Label(root, text="Motivos:", font=('Arial', 10, 'bold')).pack(anchor='w', padx=20, pady=(10,2))
reasons_txt = tk.Text(root, height=3, wrap='word', state='disabled')
reasons_txt.pack(fill='x', padx=20, pady=(0,5))

# Preview
tk.Label(root, text="Preview:", font=('Arial', 10, 'bold')).pack(anchor='w', padx=20, pady=(5,2))
preview_txt = tk.Text(root, height=6, wrap='word', state='disabled')
preview_txt.pack(fill='both', expand=True, padx=20, pady=(0,10))

# Progreso
progress_lbl = tk.Label(root, text="", font=('Arial', 11))
progress_lbl.pack(pady=5)

# Botones
btn_frame = tk.Frame(root)
btn_frame.pack(pady=10)

action_btns = []
for txt, cmd in [("Aprobar", approve), ("Saltar", skip), ("Cambiar", change_dest), ("Detalle", detail)]:
    btn = tk.Button(btn_frame, text=txt, command=cmd, state='disabled', width=10)
    btn.pack(side='left', padx=5)
    action_btns.append(btn)

tk.Button(btn_frame, text="Salir", command=root.quit, width=10).pack(side='left', padx=5)

# Ejecutar
root.mainloop()
