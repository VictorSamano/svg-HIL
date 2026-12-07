import sys
import os
import re
import json
import threading
import asyncio
from contextlib import asynccontextmanager
import tkinter as tk
from tkinter import ttk, messagebox
import uvicorn
import snap7
from snap7.util import get_bool, set_bool
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from PIL import Image, ImageTk

def ruta_recurso(relative_path):
    """ Obtiene la ruta absoluta al recurso """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- CONFIGURACIÓN DE SISTEMAS ---
# "leer": salidas del PLC que entran a la vista svg(solenoides)
# "escribir": sensores de la vista svg que se escriben en el PLC
SISTEMAS = {
    "1 cilindro": {
        "archivo": "unCilindro.html",
        "preview": "prevUno.png",
        "leer": {
            "y1": "DB1.DBX0.0",
            "y2": "DB1.DBX0.1"
        },
        "escribir": {
            "a0": "DB1.DBX0.2",
            "a1": "DB1.DBX0.3"
        }
    },
    "2 cilindros": {
        "archivo": "dosCilindros.html",
        "preview": "prevDos.png",
        "leer": {
            "y1": "DB2.DBX0.0",
            "y2": "DB2.DBX0.1",
            "y3": "DB2.DBX0.2",
            "y4": "DB2.DBX0.3"
        },
        "escribir": {
            "a0": "DB2.DBX0.4",
            "a1": "DB2.DBX0.5",
            "b0": "DB2.DBX0.6",
            "b1": "DB2.DBX0.7"
        }
    },
    "3 cilindros": {
        "archivo": "tresCilindros.html",
        "preview": "prevTres.png",
        "leer": {
            "y1": "DB3.DBX0.0",
            "y2": "DB3.DBX0.1",
            "y3": "DB3.DBX0.2",
            "y4": "DB3.DBX0.3",
            "y5": "DB3.DBX0.4",
            "y6": "DB3.DBX0.5"
        },
        "escribir": {
            "a0": "DB3.DBX0.6",
            "a1": "DB3.DBX0.7",
            "b0": "DB3.DBX1.0",
            "b1": "DB3.DBX1.1",
            "c0": "DB3.DBX1.2",
            "c1": "DB3.DBX1.3"
        }
    }
}

# --- ESTADO GLOBAL ---
plc = snap7.client.Client()
plc_lock = threading.Lock()

PLC_IP = '192.168.0.1'
RACK = 0
SLOT = 1
VISTA_ACTUAL = "index1.html"

# Diccionarios con tuplas parseadas: {"y1": (db, byte, bit), ...}
VARS_LEER = {}
VARS_ESCRIBIR = {}

callback_error_plc = None
callback_conexion_exitosa = None

# --- FUNCIONES AUXILIARES PLC ---
def leer_bit_plc(db, byte, bit):
    with plc_lock:
        data = plc.db_read(db, byte, 1)
        return get_bool(data, 0, bit)

def escribir_bit_plc(db, byte, bit, valor):
    with plc_lock:
        data = plc.db_read(db, byte, 1)
        set_bool(data, 0, bit, bool(valor))
        plc.db_write(db, byte, data)

# --- CICLO DE VIDA DE FASTAPI (LIFESPAN) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- STARTUP ---
    try:
        if not plc.get_connected():
            plc.connect(PLC_IP, RACK, SLOT)
        
        if plc.get_connected():
            print(f"Conectado al PLC ({PLC_IP}) - Vista: {VISTA_ACTUAL}")
            if callback_conexion_exitosa:
                callback_conexion_exitosa()
        else:
            raise Exception("No se pudo establecer la conexión con el PLC.")
            
    except Exception as e:
        print(f"Error conectando al PLC: {e}")
        if callback_error_plc:
            callback_error_plc(str(e))

    yield  # Mientras el servidor está activo

    # --- SHUTDOWN ---
    if plc.get_connected():
        plc.disconnect()
        print("PLC desconectado")

app = FastAPI(lifespan=lifespan)

# --- RUTAS DE FASTAPI ---
@app.get("/")
async def get():
    ruta_html = ruta_recurso(VISTA_ACTUAL)
    return FileResponse(ruta_html)

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(ruta_recurso("icono.ico"), media_type="image/x-icon")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    async def tarea_lectura():
        """ Lee del PLC (solenoides) y envía JSON al navegador """
        while True:
            if plc.get_connected():
                try:
                    estado = {}
                    for nombre, (db, byte, bit) in VARS_LEER.items():
                        estado[nombre] = leer_bit_plc(db, byte, bit)
                    await websocket.send_text(json.dumps({"status": "ok", "data": estado}))
                except Exception as e:
                    print(f"Error leyendo PLC: {e}")
                    await websocket.send_text(json.dumps({"status": "error", "msg": "Error de lectura"}))
            else:
                await websocket.send_text(json.dumps({"status": "error", "msg": "PLC Desconectado"}))
            
            await asyncio.sleep(0.05)  # 50ms para respuesta rápida de válvulas

    async def tarea_escritura():
        """ Recibe JSON del navegador (sensores) y escribe en el PLC """
        while True:
            mensaje = await websocket.receive_text()
            if plc.get_connected():
                try:
                    datos = json.loads(mensaje)
                    for nombre, valor in datos.items():
                        if nombre in VARS_ESCRIBIR:
                            db, byte, bit = VARS_ESCRIBIR[nombre]
                            escribir_bit_plc(db, byte, bit, valor)
                except Exception as e:
                    print(f"Error escribiendo PLC: {e}")

    t_leer = asyncio.create_task(tarea_lectura())
    t_escribir = asyncio.create_task(tarea_escritura())

    try:
        await asyncio.gather(t_leer, t_escribir)
    except WebSocketDisconnect:
        print("Cliente web desconectado")
    finally:
        t_leer.cancel()
        t_escribir.cancel()

# --- CONTROLADOR DEL SERVIDOR EN HILO SECUNDARIO ---
class ServerThread(threading.Thread):
    def __init__(self, host="0.0.0.0", port=8000):
        super().__init__(daemon=True)
        self.config = uvicorn.Config(app, host=host, port=port, log_level="info")
        self.server = uvicorn.Server(self.config)
        self.server.install_signal_handlers = lambda: None

    def run(self):
        self.server.run()

    def stop(self):
        self.server.should_exit = True

# --- INTERFAZ GRÁFICA CON TKINTER ---
class AppGUI:
    def __init__(self, root):
        global callback_error_plc, callback_conexion_exitosa
        
        self.root = root
        self.root.title("Control Servidor PLC")
        self.root.resizable(False, False)
        self.server_thread = None

        # Almacenan las variables y widgets generados dinámicamente
        self.vars_leer_ui = {}
        self.vars_escribir_ui = {}
        self.entries_dinamicos = []

        callback_error_plc = self.notificar_error_plc
        callback_conexion_exitosa = self.notificar_conexion_exitosa

        # Marco principal
        self.frame = ttk.Frame(root, padding=20)
        self.frame.pack(fill=tk.BOTH, expand=True)

        # Fila superior: IP y Selector de Vista
        top_frame = ttk.Frame(self.frame)
        top_frame.pack(fill=tk.X, pady=(0, 15))

        ttk.Label(top_frame, text="Dirección IP del PLC:").grid(row=0, column=0, sticky=tk.W)
        self.ip_var = tk.StringVar(value=PLC_IP)
        self.entry_ip = ttk.Entry(top_frame, textvariable=self.ip_var, width=20)
        self.entry_ip.grid(row=1, column=0, sticky=tk.EW, padx=(0, 10), pady=(5, 0))

        ttk.Label(top_frame, text="Sistema / Vista:").grid(row=0, column=1, sticky=tk.W)
        self.vista_var = tk.StringVar(value="1 cilindro")
        self.combo_vista = ttk.Combobox(
            top_frame, 
            textvariable=self.vista_var, 
            values=list(SISTEMAS.keys()), 
            state="readonly",
            width=18
        )
        self.combo_vista.grid(row=1, column=1, sticky=tk.EW, pady=(5, 0))
        self.combo_vista.bind("<<ComboboxSelected>>", self.construir_campos_io)
        
        # Contenedor para la vista previa
        self.prev_frame = ttk.LabelFrame(self.frame, text="Vista previa", padding=10)
        self.prev_frame.pack(fill=tk.X, pady=(0, 15))

        self.preview_img = None  # Referencia obligatoria para Tkinter
        self.preview_label = ttk.Label(self.prev_frame, anchor=tk.CENTER)
        self.preview_label.pack()

        # Contenedor dinámico para las direcciones I/O
        self.io_frame = ttk.LabelFrame(self.frame, text="Direcciones PLC (formato DBx.DBXy.z)", padding=10)
        self.io_frame.pack(fill=tk.X, pady=(0, 15))

        # Construir campos iniciales y cargar vista previa
        self.construir_campos_io()

        # Botones de Arrancar y Parar
        btn_frame = ttk.Frame(self.frame)
        btn_frame.pack(fill=tk.X, pady=5)

        self.btn_start = ttk.Button(btn_frame, text="Iniciar Servidor", command=self.iniciar_servidor)
        self.btn_start.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))

        self.btn_stop = ttk.Button(btn_frame, text="Detener Servidor", command=self.detener_servidor, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(5, 0))

        # Etiqueta de estado
        self.status_label = ttk.Label(self.frame, text="Estado: Detenido", foreground="red", font=("Segoe UI", 10, "bold"))
        self.status_label.pack(pady=(12, 0))

        self.root.protocol("WM_DELETE_WINDOW", self.al_cerrar)

    def actualizar_preview(self):
        """ Carga y muestra la imagen de vista previa del sistema seleccionado """
        sistema = SISTEMAS[self.vista_var.get()]
        ruta_img = ruta_recurso(sistema["preview"])

        try:
            img = Image.open(ruta_img).resize((300, 200), Image.Resampling.LANCZOS)
            self.preview_img = ImageTk.PhotoImage(img)
            self.preview_label.config(image=self.preview_img, text="")
        except Exception as e:
            self.preview_img = None
            self.preview_label.config(image="", text=f"Sin vista previa\n({sistema['preview']})")
            print(f"No se pudo cargar la vista previa '{ruta_img}': {e}")

    def construir_campos_io(self, event=None):
        """ Destruye y vuelve a crear los campos de entrada según el sistema seleccionado """
        self.actualizar_preview()

        for widget in self.io_frame.winfo_children():
            widget.destroy()

        self.vars_leer_ui.clear()
        self.vars_escribir_ui.clear()
        self.entries_dinamicos.clear()

        sistema = SISTEMAS[self.vista_var.get()]

        # Columna izquierda: Leer del PLC (Entradas al modelo)
        col_leer = ttk.Frame(self.io_frame)
        col_leer.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        ttk.Label(col_leer, text="Leer PLC (Válvulas)", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=(0, 5))

        for nombre, dir_defecto in sistema["leer"].items():
            fila = ttk.Frame(col_leer)
            fila.pack(fill=tk.X, pady=2)
            ttk.Label(fila, text=f"{nombre}:", width=5).pack(side=tk.LEFT)
            var = tk.StringVar(value=dir_defecto)
            entry = ttk.Entry(fila, textvariable=var, width=14)
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
            self.vars_leer_ui[nombre] = var
            self.entries_dinamicos.append(entry)

        # Columna derecha: Escribir al PLC (Salidas del modelo)
        col_escribir = ttk.Frame(self.io_frame)
        col_escribir.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        ttk.Label(col_escribir, text="Escribir PLC (Sensores)", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=(0, 5))

        for nombre, dir_defecto in sistema["escribir"].items():
            fila = ttk.Frame(col_escribir)
            fila.pack(fill=tk.X, pady=2)
            ttk.Label(fila, text=f"{nombre}:", width=5).pack(side=tk.LEFT)
            var = tk.StringVar(value=dir_defecto)
            entry = ttk.Entry(fila, textvariable=var, width=14)
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
            self.vars_escribir_ui[nombre] = var
            self.entries_dinamicos.append(entry)

    def parsear_direccion_bit(self, texto):
        match = re.match(r"^DB(\d+)\.DBX(\d+)\.([0-7])$", texto.strip().upper())
        if not match:
            return None
        return (int(match.group(1)), int(match.group(2)), int(match.group(3)))

    def iniciar_servidor(self):
        global PLC_IP, VISTA_ACTUAL, VARS_LEER, VARS_ESCRIBIR
        
        PLC_IP = self.ip_var.get().strip()
        VISTA_ACTUAL = SISTEMAS[self.vista_var.get()]["archivo"]

        nuevas_leer = {}
        nuevas_escribir = {}

        # Validar todas las direcciones de lectura
        for nombre, var in self.vars_leer_ui.items():
            parsed = self.parsear_direccion_bit(var.get())
            if not parsed:
                messagebox.showwarning("Dirección inválida", f"La dirección de '{nombre}' no es válida.\nUsa el formato DBx.DBXy.z (ej. DB1.DBX0.0)")
                return
            nuevas_leer[nombre] = parsed

        # Validar todas las direcciones de escritura
        for nombre, var in self.vars_escribir_ui.items():
            parsed = self.parsear_direccion_bit(var.get())
            if not parsed:
                messagebox.showwarning("Dirección inválida", f"La dirección de '{nombre}' no es válida.\nUsa el formato DBx.DBXy.z (ej. DB1.DBX0.2)")
                return
            nuevas_escribir[nombre] = parsed

        VARS_LEER = nuevas_leer
        VARS_ESCRIBIR = nuevas_escribir

        # Bloquear interfaz
        self.entry_ip.config(state=tk.DISABLED)
        self.combo_vista.config(state=tk.DISABLED)
        for entry in self.entries_dinamicos:
            entry.config(state=tk.DISABLED)

        self.btn_start.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        self.status_label.config(text=f"Conectando al PLC ({PLC_IP})...", foreground="orange")

        self.server_thread = ServerThread(host="0.0.0.0", port=8000)
        self.server_thread.start()

    def notificar_conexion_exitosa(self):
        self.root.after(0, lambda: self.status_label.config(
            text=f"Puerto 8000 | {self.vista_var.get()} | PLC: {PLC_IP}\n\nAbre el navegador y conéctate a localhost:8000", 
            foreground="green"
        ))

    def notificar_error_plc(self, mensaje_error):
        self.root.after(0, self._mostrar_alerta_y_detener, mensaje_error)

    def _mostrar_alerta_y_detener(self, mensaje_error):
        messagebox.showerror(
            "Error de conexión con PLC",
            f"El servidor no se pudo conectar al PLC en la IP {PLC_IP}.\n\nDetalle: {mensaje_error}"
        )
        self.detener_servidor()

    def detener_servidor(self):
        if self.server_thread:
            self.server_thread.stop()
            self.server_thread.join(timeout=3)
            self.server_thread = None

        self.entry_ip.config(state=tk.NORMAL)
        self.combo_vista.config(state="readonly")
        for entry in self.entries_dinamicos:
            entry.config(state=tk.NORMAL)

        self.btn_start.config(state=tk.NORMAL)
        self.btn_stop.config(state=tk.DISABLED)
        self.status_label.config(text="Estado: Detenido", foreground="red")

    def al_cerrar(self):
        self.detener_servidor()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    gui = AppGUI(root)
    root.mainloop()
