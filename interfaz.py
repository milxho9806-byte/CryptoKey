"""interfaz.py - Interfaz gráfica (Tkinter + ttk)
Integra todos los módulos. Es el archivo que se ejecuta: python interfaz.py

Diseño: tema oscuro con acento verde azulado (igual que la página web).
Por defecto solo se ve lo que se usa a diario; los datos de matemática discreta
(combinaciones, probabilidad, binario, estado de la máquina de estados) quedan
detrás del interruptor «Detalles técnicos», pensado para la presentación.
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

import almacen
import generador
import gestor
from reglas import analizar, faltantes, caracteres_validos, normalizar
from codificacion import hash_simple, a_binario
from fortaleza import combinaciones, probabilidad_adivinar, tiempo_fuerza_bruta
from red_neuronal import crear_red, caracteristicas

SEGUNDOS_PORTAPAPELES = 30    # el portapapeles se borra tras copiar una clave
SEGUNDOS_INACTIVIDAD = 300    # sin usar el programa 5 min: vuelve al login
SEGUNDOS_AVISO = 4            # los avisos de la barra inferior se apagan solos
SEGUNDOS_VER_CLAVE = 8        # la clave mostrada en la tabla se vuelve a ocultar
INTENTOS_MAXIMOS = 3
PUNTOS = "\u2022" * 8

# Paleta (la misma de la página web)
FONDO = "#0d1117"
SUPERFICIE = "#161b22"
SUPERFICIE_2 = "#1f2630"
BORDE = "#2b3440"
TEXTO = "#e6edf3"
TEXTO_SUAVE = "#8b98a5"
ACENTO = "#2dd4bf"
ACENTO_HOVER = "#5eead4"
SOBRE_ACENTO = "#04211d"
SELECCION = "#134e4a"
PELIGRO = "#e5484d"
PELIGRO_HOVER = "#f2686c"
AMARILLO = "#f5b942"

# Símbolos de los botones (todos del plano básico de Unicode: se ven en cualquier sistema)
I_COPIAR, I_EDITAR, I_BORRAR = "\u29c9", "\u270e", "\u2716"
I_GENERAR, I_OJO = "\u26a1", "\u25c9"

NIVELES = {"Débil": (PELIGRO, 33, "Nivel.Debil.Horizontal.TProgressbar"),
           "Media": (AMARILLO, 66, "Nivel.Media.Horizontal.TProgressbar"),
           "Fuerte": (ACENTO, 100, "Nivel.Fuerte.Horizontal.TProgressbar")}


def nivel_fortaleza(clave, red):
    """Débil / Media / Fuerte: combina las reglas (AND) con la red neuronal."""
    cumple = analizar(clave)["cumple"]
    fuerte_red = red.predecir(caracteristicas(clave)) == 1
    if cumple and fuerte_red:
        return "Fuerte"
    if not cumple and not fuerte_red:
        return "Débil"
    return "Media"


class App:
    def __init__(self, raiz):
        self.raiz = raiz
        self.raiz.title("CryptoKey - Gestor de contraseñas")
        self.raiz.geometry("920x640")
        self.raiz.minsize(780, 540)
        self.raiz.configure(bg=FONDO)
        self.raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.listo = False
        self.fuente = self.elegir_fuente()
        self.aplicar_estilo()
        self.datos = self.cargar_boveda()
        if self.datos is None:
            return
        self.listo = True
        self.mef = gestor.restaurar_mef(self.datos)
        self.red = crear_red()
        self.clave_maestra = ""
        self.editando = None            # índice de la cuenta que se edita
        self.indices = []               # índices reales de lo que muestra la tabla
        self.pantalla = "login"
        self.marco_form = None
        self.aviso_login = ""
        self._id_bloqueo = None
        self._id_inactividad = None
        self._id_portapapeles = None
        self._id_aviso = None
        self._id_ocultar = None
        self._copiado = None
        self._revelada = None
        self.var_detalles = tk.BooleanVar(value=False)     # apagado por defecto
        self.var_detalles.trace_add("write", lambda *a: self.al_cambiar_detalles())
        self.menu = self.crear_menu()
        self.menu_vacio = tk.Menu(self.raiz)
        # Cualquier uso del programa reinicia el reloj de inactividad
        for evento in ("<Key>", "<Button>", "<Motion>"):
            self.raiz.bind_all(evento, self.actividad, add="+")
        self.raiz.bind("<Escape>", self.al_escape)
        self.pantalla_login()

    # ---------- Estilo ----------
    def elegir_fuente(self):
        disponibles = set(tkfont.families(self.raiz))
        for nombre in ("Segoe UI", "Inter", "SF Pro Text", "Helvetica Neue", "DejaVu Sans"):
            if nombre in disponibles:
                return nombre
        return "TkDefaultFont"

    def f(self, tam=11, negrita=False):
        return (self.fuente, tam, "bold" if negrita else "normal")

    def aplicar_estilo(self):
        s = ttk.Style(self.raiz)
        s.theme_use("clam")
        s.configure(".", background=FONDO, foreground=TEXTO, font=self.f(11),
                    bordercolor=BORDE, lightcolor=BORDE, darkcolor=BORDE,
                    troughcolor=SUPERFICIE_2, focuscolor=ACENTO, insertcolor=TEXTO)
        # Botones
        s.configure("TButton", background=SUPERFICIE_2, foreground=TEXTO, borderwidth=0,
                    relief="flat", padding=(12, 7), font=self.f(11), width=-1)
        s.map("TButton", background=[("disabled", SUPERFICIE), ("active", BORDE)],
              foreground=[("disabled", "#566270")])
        s.configure("Accent.TButton", background=ACENTO, foreground=SOBRE_ACENTO,
                    font=self.f(11, True))
        s.map("Accent.TButton", background=[("disabled", "#1c4a45"), ("active", ACENTO_HOVER)],
              foreground=[("disabled", "#6f9a95")])
        s.configure("Danger.TButton", background=PELIGRO, foreground="#ffffff", font=self.f(11, True))
        s.map("Danger.TButton", background=[("disabled", "#4a2428"), ("active", PELIGRO_HOVER)],
              foreground=[("disabled", "#9c6a6e")])
        s.configure("Icon.TButton", padding=(9, 6))
        # Campos de texto
        for nombre in ("TEntry", "TSpinbox"):
            s.configure(nombre, fieldbackground=SUPERFICIE_2, foreground=TEXTO, padding=7,
                        insertcolor=TEXTO, arrowcolor=TEXTO_SUAVE, bordercolor=BORDE)
            s.map(nombre, bordercolor=[("focus", ACENTO)], lightcolor=[("focus", ACENTO)],
                  darkcolor=[("focus", ACENTO)])
        # Casillas
        s.configure("TCheckbutton", background=FONDO, foreground=TEXTO_SUAVE, indicatorbackground=SUPERFICIE_2, indicatorforeground=SOBRE_ACENTO,
                    upperbordercolor=BORDE, lowerbordercolor=BORDE)
        s.configure("Card.TCheckbutton", background=SUPERFICIE, foreground=TEXTO_SUAVE,
                    indicatorbackground=SUPERFICIE_2, indicatorforeground=SOBRE_ACENTO,
                    upperbordercolor=BORDE, lowerbordercolor=BORDE)
        for nombre in ("TCheckbutton", "Card.TCheckbutton"):
            s.map(nombre, indicatorbackground=[("selected", ACENTO)], foreground=[("active", TEXTO)],
                  background=[("active", FONDO if nombre == "TCheckbutton" else SUPERFICIE)])
        # Tabla
        s.configure("Treeview", background=SUPERFICIE, fieldbackground=SUPERFICIE, foreground=TEXTO,
                    rowheight=36, borderwidth=0, font=self.f(11))
        s.map("Treeview", background=[("selected", SELECCION)], foreground=[("selected", TEXTO)])
        s.configure("Treeview.Heading", background=SUPERFICIE_2, foreground=TEXTO_SUAVE,
                    relief="flat", padding=(10, 8), font=self.f(10, True))
        s.map("Treeview.Heading", background=[("active", SUPERFICIE_2)])
        s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        # Barras
        s.configure("Vertical.TScrollbar", background=SUPERFICIE_2, troughcolor=SUPERFICIE,
                    arrowcolor=TEXTO_SUAVE, borderwidth=0)
        s.map("Vertical.TScrollbar", background=[("active", BORDE)])
        for nombre, (color, _, estilo) in NIVELES.items():
            s.configure(estilo, background=color, troughcolor=SUPERFICIE_2, borderwidth=0,
                        thickness=8, lightcolor=color, darkcolor=color)

    def boton(self, padre, texto, comando, estilo="TButton", **kw):
        return ttk.Button(padre, text=texto, command=comando, style=estilo, takefocus=True, **kw)

    def etiqueta(self, padre, texto, tam=11, color=TEXTO, negrita=False, fondo=None, **kw):
        return tk.Label(padre, text=texto, font=self.f(tam, negrita), fg=color,
                        bg=fondo or padre.cget("bg"), **kw)

    # ---------- Utilidades ----------
    def cargar_boveda(self):
        try:
            return almacen.cargar()
        except almacen.BovedaCorrupta as e:
            if e.hay_respaldo and messagebox.askyesno(
                    "Bóveda dañada",
                    "No se pudo leer boveda.json.\n¿Restaurar la última copia de seguridad?\n"
                    "(El archivo dañado se conserva como boveda.json.corrupta)"):
                try:
                    almacen.restaurar_respaldo()
                    return almacen.cargar()
                except (OSError, ValueError, almacen.BovedaCorrupta):
                    pass
            messagebox.showerror("Bóveda dañada",
                "No se pudo abrir la bóveda. El archivo no se modificó:\n" + e.ruta)
            return None

    def guardar(self):
        try:
            almacen.guardar(self.datos)
            return True
        except OSError as e:
            messagebox.showerror("No se pudo guardar", str(e))
            return False

    def limpiar(self):
        for ident in (self._id_bloqueo, self._id_aviso, self._id_ocultar):
            if ident:
                self.raiz.after_cancel(ident)
        self._id_bloqueo = self._id_aviso = self._id_ocultar = None
        self._revelada = None
        self.marco_form = None
        for w in self.raiz.winfo_children():
            if w is not self.menu and w is not self.menu_vacio:
                w.destroy()

    def aviso(self, texto, tipo="info"):
        """Aviso pequeño en la barra inferior; se apaga solo."""
        if self.pantalla != "principal" or not self.lbl_info.winfo_exists():
            return
        color = {"info": TEXTO_SUAVE, "ok": ACENTO, "error": PELIGRO}[tipo]
        self.lbl_info.config(text=texto, fg=color)
        if self._id_aviso:
            self.raiz.after_cancel(self._id_aviso)
        self._id_aviso = self.raiz.after(SEGUNDOS_AVISO * 1000, lambda: self.lbl_info.config(text=""))

    def cerrar(self):
        if self.listo:
            self.borrar_portapapeles()
        self.raiz.destroy()

    def crear_menu(self):
        barra = tk.Menu(self.raiz)
        archivo = tk.Menu(barra, tearoff=0)
        archivo.add_command(label="Cambiar clave maestra...", command=self.dialogo_cambiar_maestra)
        archivo.add_command(label="Exportar respaldo...", command=self.exportar_respaldo)
        archivo.add_command(label="Importar respaldo...", command=self.importar_respaldo)
        archivo.add_separator()
        archivo.add_command(label="Bloquear ahora", command=self.bloquear)
        archivo.add_command(label="Salir", command=self.cerrar)
        barra.add_cascade(label="Archivo", menu=archivo)
        return barra

    def al_escape(self, evento=None):
        if self.pantalla == "principal" and self.marco_form is not None:
            self.cerrar_formulario()

    def al_cambiar_detalles(self):
        """Enciende o apaga los datos técnicos en la pantalla que esté abierta."""
        if self.pantalla == "login":
            self.mostrar_estado_login()
        elif self.pantalla == "principal" and self.marco_form is not None:
            self.actualizar_medidor()

    def casilla_detalles(self, padre, estilo):
        return ttk.Checkbutton(padre, text="Detalles técnicos", variable=self.var_detalles, style=estilo)

    # ---------- Pantalla 1: login ----------
    def dibujar_candado(self, padre):
        c = tk.Canvas(padre, width=64, height=64, bg=SUPERFICIE, highlightthickness=0)
        c.create_arc(20, 8, 44, 40, start=0, extent=180, style="arc", outline=ACENTO, width=5)
        c.create_line(20, 24, 20, 30, fill=ACENTO, width=5)
        c.create_line(44, 24, 44, 30, fill=ACENTO, width=5)
        c.create_rectangle(12, 28, 52, 58, fill=ACENTO, outline=ACENTO)
        c.create_oval(28, 36, 36, 44, fill=SOBRE_ACENTO, outline=SOBRE_ACENTO)
        c.create_rectangle(30, 42, 34, 51, fill=SOBRE_ACENTO, outline=SOBRE_ACENTO)
        return c

    def pantalla_login(self):
        self.limpiar()
        self.pantalla = "login"
        self.raiz.config(menu=self.menu_vacio)
        primera_vez = self.datos["maestra"] is None
        tarjeta = tk.Frame(self.raiz, bg=SUPERFICIE, highlightthickness=1,
                           highlightbackground=BORDE, padx=36, pady=28)
        tarjeta.place(relx=0.5, rely=0.5, anchor="center")
        self.dibujar_candado(tarjeta).pack(pady=(0, 10))
        self.etiqueta(tarjeta, "CryptoKey", 22, negrita=True).pack()
        sub = "Crea tu clave maestra" if primera_vez else "Ingresa tu clave maestra"
        self.etiqueta(tarjeta, sub, 12, TEXTO_SUAVE).pack(pady=(2, 18))

        self.ent_maestra, self.ent_confirma = None, None
        self.ent_maestra = self.campo_clave(tarjeta)
        if primera_vez:
            self.etiqueta(tarjeta, "Confírmala", 10, TEXTO_SUAVE, anchor="w").pack(fill="x", pady=(10, 2))
            self.ent_confirma = self.campo_clave(tarjeta, con_ojo=False)
            self.etiqueta(tarjeta, "Mínimo 8 caracteres, con minúscula, mayúscula, número y\n"
                          "símbolo. Si la olvidas, no hay forma de recuperar tus cuentas.",
                          10, TEXTO_SUAVE, justify="left").pack(pady=(10, 0))
        self.lbl_msg = self.etiqueta(tarjeta, "", 11, TEXTO_SUAVE, wraplength=330, justify="center")
        self.lbl_msg.pack(pady=(12, 4))
        self.btn_entrar = self.boton(tarjeta, "Continuar", self.validar_login, "Accent.TButton")
        self.btn_entrar.pack(fill="x", pady=(4, 0), ipady=3)
        self.lbl_estado = self.etiqueta(tarjeta, "", 10, TEXTO_SUAVE)
        self.casilla_detalles(tarjeta, "Card.TCheckbutton").pack(pady=(14, 0))
        self.lbl_estado.pack(pady=(4, 0))
        if self.aviso_login:
            self.lbl_msg.config(text=self.aviso_login)
        elif self.mef.estado in ("FALLO_1", "FALLO_2"):
            self.lbl_msg.config(text=self.texto_intentos(self.mef.estado, falló=False))
        self.aviso_login = ""
        self.mostrar_estado_login()
        self.ent_maestra.focus_set()
        self.actualizar_bloqueo()

    def campo_clave(self, padre, con_ojo=True):
        """Campo de clave oculta con botón de ojo; Enter confirma."""
        fila = tk.Frame(padre, bg=SUPERFICIE)
        fila.pack(fill="x")
        ent = ttk.Entry(fila, show="*", width=30, font=self.f(12))
        ent.pack(side="left", fill="x", expand=True)
        ent.bind("<Return>", lambda e: self.validar_login())
        if con_ojo:
            def alternar():
                ocultar = "" if ent.cget("show") == "*" else "*"
                ent.config(show=ocultar)
                if self.ent_confirma is not None:
                    self.ent_confirma.config(show=ocultar)
            self.boton(fila, I_OJO, alternar, "Icon.TButton").pack(side="left", padx=(6, 0))
        return ent

    def texto_intentos(self, estado, falló=True):
        restan = INTENTOS_MAXIMOS - {"FALLO_1": 1, "FALLO_2": 2}[estado]
        palabra = "intento" if restan == 1 else "intentos"
        inicio = "Clave incorrecta. " if falló else ""
        return inicio + "Te quedan %d %s." % (restan, palabra)

    def mostrar_estado_login(self):
        if self.var_detalles.get():
            self.lbl_estado.config(text="Estado: " + self.mef.estado)
        else:
            self.lbl_estado.config(text="")

    def actualizar_bloqueo(self):
        """Mientras dure el bloqueo: botón desactivado y cuenta regresiva."""
        if self._id_bloqueo:
            self.raiz.after_cancel(self._id_bloqueo)
            self._id_bloqueo = None
        if self.mef.estado != "BLOQUEADO":
            return
        resto = gestor.segundos_restantes(self.datos)
        if resto > 0:
            self.btn_entrar.config(state="disabled")
            self.lbl_msg.config(fg=PELIGRO, text="Demasiados intentos. Podrás volver a intentarlo en %02d:%02d."
                                % (resto // 60, resto % 60))
            self._id_bloqueo = self.raiz.after(1000, self.actualizar_bloqueo)
            return
        # Se cumplió el tiempo: BLOQUEADO -> INICIO
        self.mef = gestor.restaurar_mef(self.datos)
        self.guardar()
        self.btn_entrar.config(state="normal")
        self.lbl_msg.config(fg=TEXTO_SUAVE, text="Ya puedes intentarlo de nuevo.")
        self.mostrar_estado_login()

    def validar_login(self):
        clave = normalizar(self.ent_maestra.get())
        if self.datos["maestra"] is None:          # primera vez: se crea
            problema = gestor.problemas_clave_maestra(clave)
            if problema:
                self.lbl_msg.config(fg=PELIGRO, text=problema)
                return
            if clave != normalizar(self.ent_confirma.get()):
                self.lbl_msg.config(fg=PELIGRO, text="Las dos claves no son iguales. Escríbelas de nuevo.")
                return
            self.datos["maestra"] = hash_simple(clave)
            if self.guardar():
                self.iniciar_sesion(clave)
            else:
                self.datos["maestra"] = None
            return
        if self.mef.estado == "BLOQUEADO":         # ya bloqueado: no se puede intentar
            return
        correcto = gestor.clave_maestra_correcta(self.datos, clave)
        estado = gestor.registrar_intento(self.datos, self.mef, correcto)
        self.guardar()                             # el estado sobrevive al cierre
        self.mostrar_estado_login()
        if estado == "ACCESO":
            self.iniciar_sesion(clave)
        elif estado == "BLOQUEADO":
            self.btn_entrar.config(state="disabled")
            self.ent_maestra.delete(0, tk.END)
            self.actualizar_bloqueo()
        else:
            self.lbl_msg.config(fg=PELIGRO, text=self.texto_intentos(estado))
            self.ent_maestra.delete(0, tk.END)

    def iniciar_sesion(self, clave):
        self.clave_maestra = clave
        self.pantalla_principal()
        self.programar_autobloqueo()

    # ---------- Bloqueo por inactividad ----------
    def actividad(self, evento=None):
        if self.clave_maestra:
            self.programar_autobloqueo()

    def programar_autobloqueo(self):
        if self._id_inactividad:
            self.raiz.after_cancel(self._id_inactividad)
        self._id_inactividad = self.raiz.after(SEGUNDOS_INACTIVIDAD * 1000, self.bloquear_por_inactividad)

    def bloquear_por_inactividad(self):
        self.bloquear("Sesión bloqueada por inactividad.")

    def bloquear(self, motivo=""):
        if self._id_inactividad:
            self.raiz.after_cancel(self._id_inactividad)
            self._id_inactividad = None
        self.borrar_portapapeles()
        self.clave_maestra = ""
        self.editando = None
        self.mef = gestor.restaurar_mef(self.datos)   # nueva sesión: vuelve a INICIO
        self.aviso_login = motivo
        self.pantalla_login()

    # ---------- Pantalla 2: gestor ----------
    def pantalla_principal(self):
        self.limpiar()
        self.pantalla = "principal"
        self.raiz.config(menu=self.menu)
        self.editando = None

        # Barra superior: título, búsqueda y acciones principales
        sup = tk.Frame(self.raiz, bg=FONDO)
        sup.pack(side="top", fill="x", padx=20, pady=(16, 10))
        self.etiqueta(sup, "CryptoKey", 18, negrita=True).pack(side="left")
        self.boton(sup, "+ Agregar cuenta", lambda: self.abrir_formulario(), "Accent.TButton").pack(side="right")
        self.casilla_detalles(sup, "TCheckbutton").pack(side="right", padx=16)
        self.var_busqueda = tk.StringVar()
        self.var_busqueda.trace_add("write", lambda *a: self.refrescar_lista())
        self.ent_busqueda = ttk.Entry(sup, textvariable=self.var_busqueda, width=26)
        self.ent_busqueda.pack(side="right", padx=(0, 4))
        self.etiqueta(sup, "Buscar", 10, TEXTO_SUAVE).pack(side="right", padx=(0, 8))

        # Barra inferior de avisos
        inf = tk.Frame(self.raiz, bg=SUPERFICIE_2)
        inf.pack(side="bottom", fill="x")
        self.lbl_info = tk.Label(inf, text="", font=self.f(10), bg=SUPERFICIE_2, fg=TEXTO_SUAVE,
                                 anchor="w", justify="left", padx=20, pady=7)
        self.lbl_info.pack(fill="x")
        inf.bind("<Configure>", lambda e: self.lbl_info.config(wraplength=max(200, e.width - 40)))

        self.cuerpo = tk.Frame(self.raiz, bg=FONDO)
        self.cuerpo.pack(fill="both", expand=True, padx=20, pady=(0, 14))

        # Tabla de cuentas
        self.panel_tabla = tk.Frame(self.cuerpo, bg=FONDO)
        self.panel_tabla.pack(side="left", fill="both", expand=True)
        marco_tabla = tk.Frame(self.panel_tabla, bg=SUPERFICIE, highlightthickness=1,
                               highlightbackground=BORDE)
        marco_tabla.pack(fill="both", expand=True)
        self.marco_tabla = marco_tabla
        barra = ttk.Scrollbar(marco_tabla, orient="vertical")
        barra.pack(side="right", fill="y")
        self.tabla = ttk.Treeview(marco_tabla, columns=("sitio", "usuario", "clave"), show="headings",
                                  selectmode="browse", yscrollcommand=barra.set)
        for col, texto, ancho, estira in (("sitio", "Sitio", 220, True), ("usuario", "Usuario", 240, True),
                                          ("clave", "Contraseña", 130, False)):
            self.tabla.heading(col, text=texto, anchor="w")
            self.tabla.column(col, width=ancho, minwidth=90, stretch=estira, anchor="w")
        self.tabla.pack(side="left", fill="both", expand=True)
        barra.config(command=self.tabla.yview)
        self.tabla.bind("<Double-Button-1>", self.al_doble_clic)
        self.tabla.bind("<<TreeviewSelect>>", self.al_seleccionar)
        self.tabla.bind("<Return>", lambda e: self.copiar_clave())
        self.lbl_vacio = tk.Label(marco_tabla, text="", font=self.f(12), fg=TEXTO_SUAVE, bg=SUPERFICIE,
                                  justify="center")

        # Datos técnicos de la clave en edición (solo con «Detalles técnicos» encendido)
        self.lbl_tecnico = tk.Label(self.panel_tabla, text="", font=self.f(10), fg=TEXTO_SUAVE,
                                    bg=SUPERFICIE, anchor="w", justify="left", padx=14, pady=8,
                                    highlightthickness=1, highlightbackground=BORDE)

        # Acciones sobre la cuenta seleccionada
        acc = tk.Frame(self.panel_tabla, bg=FONDO)
        self.fila_acciones = acc
        acc.pack(side="bottom", fill="x", pady=(10, 0), before=marco_tabla)   # siempre visible
        self.acciones = [
            self.boton(acc, I_COPIAR + "  Usuario", self.copiar_usuario),
            self.boton(acc, I_COPIAR + "  Clave", self.copiar_clave),
            self.boton(acc, I_OJO + "  Ver", self.mostrar_cuenta),
            self.boton(acc, I_EDITAR + "  Editar", self.editar_cuenta),
        ]
        for b in self.acciones:
            b.pack(side="left", padx=(0, 8))
        self.btn_eliminar = self.boton(acc, I_BORRAR + "  Eliminar", self.eliminar_cuenta, "Danger.TButton")
        self.btn_eliminar.pack(side="right")
        self.acciones.append(self.btn_eliminar)
        self.actualizar_acciones()
        self.refrescar_lista()
        self.ent_busqueda.focus_set()

    # ----- Formulario (se abre con «+ Agregar cuenta») -----
    def abrir_formulario(self, indice=None):
        if self.marco_form is not None:
            self.cerrar_formulario()
        self.editando = indice
        form = tk.Frame(self.cuerpo, bg=SUPERFICIE, highlightthickness=1, highlightbackground=BORDE,
                        padx=16, pady=12, width=340)
        form.pack_propagate(False)                  # ancho fijo: la tabla conserva su espacio
        form.pack(side="right", fill="y", padx=(14, 0), before=self.panel_tabla)
        self.marco_form = form
        titulo = "Nueva cuenta" if indice is None else "Editar cuenta"
        self.etiqueta(form, titulo, 14, negrita=True).pack(anchor="w", pady=(0, 2))

        # Guardar / cancelar: van abajo y se empaquetan primero, así nunca se cortan
        pie = tk.Frame(form, bg=SUPERFICIE)
        pie.pack(side="bottom", fill="x", pady=(8, 0))
        texto = "Guardar cuenta" if indice is None else "Actualizar cuenta"
        self.btn_guardar = self.boton(pie, texto, self.guardar_cuenta, "Accent.TButton")
        self.btn_guardar.pack(side="left", fill="x", expand=True, ipady=2)
        self.boton(pie, "Cancelar", self.cerrar_formulario).pack(side="left", padx=(8, 0))

        def campo(texto):
            self.etiqueta(form, texto, 10, TEXTO_SUAVE).pack(anchor="w", pady=(6, 2))
            e = ttk.Entry(form, width=32)
            e.pack(fill="x")
            e.bind("<Return>", lambda ev: self.guardar_cuenta())
            return e
        self.ent_sitio = campo("Sitio")
        self.ent_usuario = campo("Usuario")
        self.etiqueta(form, "Contraseña", 10, TEXTO_SUAVE).pack(anchor="w", pady=(6, 2))
        fila = tk.Frame(form, bg=SUPERFICIE)
        fila.pack(fill="x")
        self.ent_clave = ttk.Entry(fila, show="*", width=26)
        self.ent_clave.pack(side="left", fill="x", expand=True)
        self.ent_clave.bind("<KeyRelease>", self.actualizar_medidor)
        self.ent_clave.bind("<Return>", lambda ev: self.guardar_cuenta())
        self.boton(fila, I_OJO, self.alternar_mostrar, "Icon.TButton").pack(side="left", padx=(6, 0))

        # Generador
        gen = tk.Frame(form, bg=SUPERFICIE)
        gen.pack(fill="x", pady=(8, 0))
        self.etiqueta(gen, "Largo", 10, TEXTO_SUAVE).pack(side="left")
        self.var_largo = tk.StringVar(value="16")
        ttk.Spinbox(gen, from_=generador.LARGO_MIN, to=generador.LARGO_MAX, width=3,
                    textvariable=self.var_largo).pack(side="left", padx=6)
        self.var_simbolos = tk.IntVar(value=1)
        ttk.Checkbutton(gen, text="Símbolos", variable=self.var_simbolos,
                        style="Card.TCheckbutton").pack(side="left")
        self.boton(gen, I_GENERAR + "  Generar", self.generar).pack(side="right")

        # Medidor de fortaleza: barra de color + lo que le falta a la clave
        self.barra_nivel = ttk.Progressbar(form, maximum=100, value=0, mode="determinate")
        self.barra_nivel.pack(fill="x", pady=(10, 3))
        self.lbl_nivel = self.etiqueta(form, "", 11, TEXTO_SUAVE, negrita=True, anchor="w")
        self.lbl_nivel.pack(fill="x")
        self.lbl_falta = self.etiqueta(form, "", 10, TEXTO_SUAVE, anchor="w", justify="left", wraplength=300)
        self.lbl_falta.pack(fill="x")


        if indice is not None:
            cuenta = self.datos["cuentas"][indice]
            self.ent_sitio.insert(0, cuenta["sitio"])
            self.ent_usuario.insert(0, cuenta["usuario"])
            self.ent_clave.insert(0, gestor.obtener_clave(self.datos, indice, self.clave_maestra))
        self.actualizar_medidor()
        self.ent_sitio.focus_set()

    def cerrar_formulario(self):
        """Cierra el formulario y cancela cualquier edición."""
        if self.marco_form is not None:
            self.marco_form.destroy()
        self.marco_form = None
        self.editando = None
        self.poner_tecnico("")

    def alternar_mostrar(self):
        self.ent_clave.config(show="" if self.ent_clave.cget("show") == "*" else "*")

    def poner_tecnico(self, texto):
        if texto:
            self.lbl_tecnico.config(text=texto)
            self.lbl_tecnico.pack(side="bottom", fill="x", pady=(10, 0), before=self.marco_tabla)
        else:
            self.lbl_tecnico.pack_forget()

    def actualizar_medidor(self, evento=None):
        if self.marco_form is None:
            self.poner_tecnico("")
            return
        clave = self.ent_clave.get()
        if clave == "":
            self.barra_nivel.config(value=0)
            self.lbl_nivel.config(text="")
            self.lbl_falta.config(text="")
            self.poner_tecnico("")
            return
        nivel = nivel_fortaleza(clave, self.red)
        color, valor, estilo = NIVELES[nivel]
        self.barra_nivel.config(value=valor, style=estilo)
        self.lbl_nivel.config(text=nivel, fg=color)
        faltan = faltantes(clave)
        self.lbl_falta.config(text=("Te falta: " + ", ".join(faltan)) if faltan else "")
        if self.var_detalles.get():
            veredicto = "FUERTE" if self.red.predecir(caracteristicas(clave)) == 1 else "DÉBIL"
            self.poner_tecnico((
                "Red neuronal: " + veredicto + "\n"
                "Combinaciones: " + format(combinaciones(clave), ",") + "\n"
                "Prob. de adivinarla: " + format(probabilidad_adivinar(clave), ".2e") + "\n"
                "Fuerza bruta: " + tiempo_fuerza_bruta(clave) + "\n"
                "Binario (3 primeros caracteres): " + a_binario(clave[:3])))
        else:
            self.poner_tecnico("")

    def generar(self):
        try:
            largo = int(self.var_largo.get())
            simbolos = bool(self.var_simbolos.get())
            clave = generador.generar(largo, simbolos)
        except ValueError:
            self.aviso("El largo debe ser un número entre %d y %d."
                       % (generador.LARGO_MIN, generador.LARGO_MAX), "error")
            return
        self.ent_clave.delete(0, tk.END)
        self.ent_clave.insert(0, clave)
        self.actualizar_medidor()
        texto = "Contraseña generada."
        if self.var_detalles.get():       # el texto de inclusión-exclusión es solo para la demo
            grupos = generador.clases(simbolos)
            validas = generador.cantidad_validas(largo, grupos)
            porcentaje = 100 * generador.proporcion_validas(largo, grupos)
            texto += (" Inclusión-exclusión: de las "
                      + format(sum(len(g) for g in grupos) ** largo, ",") + " claves posibles de ese largo, "
                      + format(validas, ",") + " (" + format(porcentaje, ".1f")
                      + " %) usan las " + str(len(grupos)) + " clases de caracteres.")
        self.aviso(texto, "ok")

    def guardar_cuenta(self):
        if self.marco_form is None:
            return
        sitio = self.ent_sitio.get().strip()
        usuario = self.ent_usuario.get().strip()
        clave = normalizar(self.ent_clave.get())
        if sitio == "" or clave == "":
            self.aviso("Completa el sitio y la contraseña.", "error")
            return
        if not caracteres_validos(clave):
            self.aviso("La contraseña tiene un carácter que no se admite. Quítalo o usa el generador.", "error")
            return
        # Clave débil: la red neuronal advierte antes de guardar
        debil = self.red.predecir(caracteristicas(clave)) == 0 or not analizar(clave)["cumple"]
        if debil and not messagebox.askyesno("Contraseña débil",
                "La red neuronal la clasifica como débil o no cumple las reglas.\n"
                "¿Guardarla de todos modos?"):
            return
        repetidas = gestor.cuentas_con_misma_clave(self.datos, clave, self.clave_maestra,
                                                   ignorar=self.editando)
        if repetidas and not messagebox.askyesno("Contraseña repetida",
                "Ya usas esta contraseña en: " + ", ".join(repetidas) +
                "\nReutilizarla es riesgoso. ¿Guardarla igualmente?"):
            return
        copia = list(self.datos["cuentas"])         # por si falla el guardado en disco
        if self.editando is None:
            gestor.agregar_cuenta(self.datos, sitio, usuario, clave, self.clave_maestra)
            mensaje = "Cuenta guardada."
        else:
            gestor.editar_cuenta(self.datos, self.editando, sitio, usuario, clave, self.clave_maestra)
            mensaje = "Cuenta actualizada."
        if not self.guardar():
            self.datos["cuentas"] = copia
            return
        self.cerrar_formulario()
        self.refrescar_lista()
        self.aviso(mensaje, "ok")

    # ---------- Tabla de cuentas ----------
    def refrescar_lista(self):
        self.ocultar_clave()
        self.indices = gestor.buscar(self.datos, self.var_busqueda.get())
        self.tabla.delete(*self.tabla.get_children())
        for i in self.indices:
            cuenta = self.datos["cuentas"][i]
            self.tabla.insert("", "end", iid=str(i), values=(cuenta["sitio"], cuenta["usuario"], PUNTOS))
        if self.indices:
            self.lbl_vacio.place_forget()
        else:
            hay_busqueda = self.var_busqueda.get().strip() != ""
            self.lbl_vacio.config(text="Ninguna cuenta coincide con la búsqueda." if hay_busqueda else
                                  "Aún no hay cuentas.\nPulsa «+ Agregar cuenta» para guardar la primera.")
            self.lbl_vacio.place(relx=0.5, rely=0.45, anchor="center")
        self.actualizar_acciones()

    def al_seleccionar(self, evento=None):
        self.ocultar_clave()
        self.actualizar_acciones()

    def actualizar_acciones(self):
        estado = "normal" if self.tabla.selection() else "disabled"
        for b in self.acciones:
            b.config(state=estado)

    def al_doble_clic(self, evento):
        if self.tabla.identify_row(evento.y):
            self.copiar_clave()

    def cuenta_seleccionada(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            self.aviso("Selecciona una cuenta de la tabla.", "error")
            return None
        return int(seleccion[0])

    def mostrar_cuenta(self):
        """Muestra la clave en la fila unos segundos (sin ventana emergente)."""
        i = self.cuenta_seleccionada()
        if i is None:
            return
        if self._revelada == i:
            self.ocultar_clave()
            return
        self.ocultar_clave()
        cuenta = self.datos["cuentas"][i]
        original = gestor.obtener_clave(self.datos, i, self.clave_maestra)
        self.tabla.item(str(i), values=(cuenta["sitio"], cuenta["usuario"], original))
        self._revelada = i
        self._id_ocultar = self.raiz.after(SEGUNDOS_VER_CLAVE * 1000, self.ocultar_clave)

    def ocultar_clave(self):
        if self._id_ocultar:
            self.raiz.after_cancel(self._id_ocultar)
            self._id_ocultar = None
        if self._revelada is not None:
            iid = str(self._revelada)
            if self.tabla.exists(iid):
                cuenta = self.datos["cuentas"][self._revelada]
                self.tabla.item(iid, values=(cuenta["sitio"], cuenta["usuario"], PUNTOS))
            self._revelada = None

    def editar_cuenta(self):
        i = self.cuenta_seleccionada()
        if i is not None:
            self.abrir_formulario(i)

    def eliminar_cuenta(self):
        i = self.cuenta_seleccionada()
        if i is None:
            return
        cuenta = self.datos["cuentas"][i]
        if not messagebox.askyesno("Eliminar cuenta",
                "¿Eliminar la cuenta de «" + cuenta["sitio"] + "»?\nEsta acción no se puede deshacer."):
            return
        self.cerrar_formulario()                    # los índices cambian al borrar
        eliminada = gestor.eliminar_cuenta(self.datos, i)
        if not self.guardar():
            self.datos["cuentas"].insert(i, eliminada)
            return
        self.refrescar_lista()
        self.aviso("Cuenta eliminada.", "ok")

    # ---------- Portapapeles ----------
    def copiar_clave(self):
        i = self.cuenta_seleccionada()
        if i is not None:
            self.copiar(gestor.obtener_clave(self.datos, i, self.clave_maestra), "Contraseña copiada.")

    def copiar_usuario(self):
        i = self.cuenta_seleccionada()
        if i is not None:
            self.copiar(self.datos["cuentas"][i]["usuario"], "Usuario copiado.")

    def copiar(self, texto, mensaje):
        self.borrar_portapapeles()
        self.raiz.clipboard_clear()
        self.raiz.clipboard_append(texto)
        self._copiado = texto
        self._id_portapapeles = self.raiz.after(SEGUNDOS_PORTAPAPELES * 1000, self.borrar_portapapeles)
        self.aviso(mensaje + " Se borrará del portapapeles en " + str(SEGUNDOS_PORTAPAPELES) + " s.", "ok")

    def borrar_portapapeles(self):
        if self._id_portapapeles:
            self.raiz.after_cancel(self._id_portapapeles)
            self._id_portapapeles = None
        if self._copiado is None:
            return
        try:
            if self.raiz.clipboard_get() == self._copiado:   # no borrar si copiaste otra cosa
                self.raiz.clipboard_clear()
        except tk.TclError:
            pass
        self._copiado = None

    # ---------- Menú Archivo ----------
    def dialogo_cambiar_maestra(self):
        if not self.clave_maestra:
            return
        top = tk.Toplevel(self.raiz, bg=SUPERFICIE, padx=26, pady=20)
        top.title("Cambiar clave maestra")
        top.transient(self.raiz)
        top.resizable(False, False)
        self.etiqueta(top, "Cambiar clave maestra", 15, negrita=True).pack(anchor="w")
        entradas = []
        for etiqueta in ("Clave actual", "Clave nueva", "Confirmar clave nueva"):
            self.etiqueta(top, etiqueta, 10, TEXTO_SUAVE).pack(anchor="w", pady=(10, 2))
            e = ttk.Entry(top, show="*", width=34)
            e.pack(fill="x")
            entradas.append(e)
        error = self.etiqueta(top, "", 10, PELIGRO, wraplength=300, justify="left")
        error.pack(anchor="w", pady=(10, 0))

        def aceptar(evento=None):
            actual, nueva, confirma = [normalizar(e.get()) for e in entradas]
            if nueva != confirma:
                error.config(text="La clave nueva y su confirmación no son iguales.")
                return
            if actual != self.clave_maestra:
                error.config(text="La clave actual no es correcta.")
                return
            anteriores = ([dict(c) for c in self.datos["cuentas"]], self.datos["maestra"])
            try:
                gestor.cambiar_maestra(self.datos, actual, nueva)
            except ValueError as e:
                error.config(text=str(e))
                return
            if not self.guardar():
                self.datos["cuentas"], self.datos["maestra"] = anteriores
                return
            self.clave_maestra = nueva
            top.destroy()
            self.aviso("Clave maestra cambiada; todas las cuentas se volvieron a cifrar.", "ok")

        for e in entradas:
            e.bind("<Return>", aceptar)
        top.bind("<Escape>", lambda ev: top.destroy())
        pie = tk.Frame(top, bg=SUPERFICIE)
        pie.pack(fill="x", pady=(14, 0))
        self.boton(pie, "Cambiar", aceptar, "Accent.TButton").pack(side="left", fill="x", expand=True)
        self.boton(pie, "Cancelar", top.destroy).pack(side="left", padx=(8, 0))
        entradas[0].focus_set()
        try:
            top.wait_visibility()
            top.grab_set()
        except tk.TclError:
            pass

    def exportar_respaldo(self):
        destino = filedialog.asksaveasfilename(
            parent=self.raiz, title="Guardar respaldo", defaultextension=".json",
            initialfile="respaldo_boveda.json", filetypes=[("Bóveda JSON", "*.json")])
        if not destino:
            return
        try:
            almacen.exportar(destino)
        except (OSError, ValueError) as e:
            messagebox.showerror("No se pudo exportar", str(e))
            return
        self.aviso("Respaldo guardado. Contiene tus contraseñas cifradas: guárdalo en un lugar seguro.", "ok")

    def importar_respaldo(self):
        origen = filedialog.askopenfilename(
            parent=self.raiz, title="Elegir respaldo", filetypes=[("Bóveda JSON", "*.json")])
        if not origen:
            return
        try:
            nuevos = almacen.leer_respaldo(origen)
        except ValueError as e:
            messagebox.showerror("Respaldo no válido", str(e))
            return
        if not messagebox.askyesno("Importar respaldo",
                "Esto reemplaza TODAS las cuentas y la clave maestra actuales por las del respaldo.\n"
                "¿Continuar?"):
            return
        anteriores = self.datos
        self.datos = nuevos
        if not self.guardar():
            self.datos = anteriores
            return
        self.bloquear("Respaldo importado. Ingresa con la clave maestra del respaldo.")


if __name__ == "__main__":
    raiz = tk.Tk()
    app = App(raiz)
    if app.listo:
        raiz.mainloop()
    else:
        raiz.destroy()
