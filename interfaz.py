"""interfaz.py - Interfaz gráfica (Tkinter)
Integra todos los módulos. Es el archivo que se ejecuta: python interfaz.py
"""

import tkinter as tk
from tkinter import filedialog, messagebox

import almacen
import generador
import gestor
from reglas import analizar, faltantes, caracteres_validos, normalizar
from codificacion import hash_simple, a_binario
from fortaleza import combinaciones, probabilidad_adivinar, tiempo_fuerza_bruta
from red_neuronal import crear_red, caracteristicas

SEGUNDOS_PORTAPAPELES = 30    # el portapapeles se borra tras copiar una clave
SEGUNDOS_INACTIVIDAD = 300    # sin usar el programa 5 min: vuelve al login


class App:
    def __init__(self, raiz):
        self.raiz = raiz
        self.raiz.title("CryptoKey - Gestor de contraseñas")
        self.raiz.geometry("580x740")
        self.raiz.minsize(540, 660)
        self.raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.listo = False
        self.datos = self.cargar_boveda()
        if self.datos is None:
            return
        self.listo = True
        self.mef = gestor.restaurar_mef(self.datos)
        self.red = crear_red()
        self.clave_maestra = ""
        self.editando = None            # índice de la cuenta que se edita
        self.indices = []               # índices reales de lo que muestra la lista
        self.aviso_login = ""
        self._id_bloqueo = None
        self._id_inactividad = None
        self._id_portapapeles = None
        self._copiado = None
        self.menu = self.crear_menu()
        self.menu_vacio = tk.Menu(self.raiz)
        # Cualquier uso del programa reinicia el reloj de inactividad
        for evento in ("<Key>", "<Button>", "<Motion>"):
            self.raiz.bind_all(evento, self.actividad, add="+")
        self.pantalla_login()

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
        if self._id_bloqueo:
            self.raiz.after_cancel(self._id_bloqueo)
            self._id_bloqueo = None
        for w in self.raiz.winfo_children():
            if w is not self.menu and w is not self.menu_vacio:
                w.destroy()

    def aviso(self, texto):
        self.lbl_info.config(text=texto)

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

    # ---------- Pantalla 1: login ----------
    def pantalla_login(self):
        self.limpiar()
        self.raiz.config(menu=self.menu_vacio)
        primera_vez = self.datos["maestra"] is None
        marco = tk.Frame(self.raiz)
        marco.pack(expand=True)
        titulo = "Crea tu clave maestra" if primera_vez else "Ingresa tu clave maestra"
        tk.Label(marco, text=titulo, font=("Arial", 14, "bold")).pack(pady=(0, 15))
        self.ent_maestra = tk.Entry(marco, show="*", width=30)
        self.ent_maestra.pack(pady=5)
        self.ent_maestra.bind("<Return>", lambda e: self.validar_login())
        self.ent_confirma = None
        if primera_vez:
            tk.Label(marco, text="Confírmala").pack()
            self.ent_confirma = tk.Entry(marco, show="*", width=30)
            self.ent_confirma.pack(pady=5)
            self.ent_confirma.bind("<Return>", lambda e: self.validar_login())
            tk.Label(marco, fg="gray", justify="center",
                     text="Mínimo 8 caracteres, con minúscula, mayúscula,\n"
                          "número y símbolo. Si la olvidas, no hay forma\n"
                          "de recuperar tus cuentas.").pack(pady=6)
        self.btn_entrar = tk.Button(marco, text="Continuar", command=self.validar_login)
        self.btn_entrar.pack(pady=10)
        self.lbl_estado = tk.Label(marco, text="Estado: " + self.mef.estado)
        self.lbl_estado.pack()
        tk.Label(marco, text=self.aviso_login, fg="gray").pack(pady=6)
        self.aviso_login = ""
        self.ent_maestra.focus_set()
        self.actualizar_bloqueo()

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
            self.lbl_estado.config(text="Estado: BLOQUEADO - reintenta en %02d:%02d"
                                   % (resto // 60, resto % 60))
            self._id_bloqueo = self.raiz.after(1000, self.actualizar_bloqueo)
            return
        # Se cumplió el tiempo: BLOQUEADO -> INICIO
        self.mef = gestor.restaurar_mef(self.datos)
        self.guardar()
        self.btn_entrar.config(state="normal")
        self.lbl_estado.config(text="Estado: " + self.mef.estado)

    def validar_login(self):
        clave = normalizar(self.ent_maestra.get())
        if self.datos["maestra"] is None:          # primera vez: se crea
            problema = gestor.problemas_clave_maestra(clave)
            if problema:
                messagebox.showwarning("Clave débil", problema)
                return
            if clave != normalizar(self.ent_confirma.get()):
                messagebox.showwarning("No coinciden", "Las dos claves no son iguales.")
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
        self.lbl_estado.config(text="Estado: " + estado)
        if estado == "ACCESO":
            self.iniciar_sesion(clave)
        elif estado == "BLOQUEADO":
            self.btn_entrar.config(state="disabled")
            minutos = int(gestor.segundos_restantes(self.datos) // 60) + 1
            messagebox.showerror("Bloqueado",
                "Demasiados intentos fallidos.\nPodrás intentarlo de nuevo en unos "
                + str(minutos) + " minutos.")
            self.actualizar_bloqueo()
        else:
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
        self.raiz.config(menu=self.menu)
        self.editando = None

        # Formulario
        self.marco_form = tk.LabelFrame(self.raiz, text="Nueva cuenta", padx=10, pady=8)
        self.marco_form.pack(fill="x", padx=12, pady=(10, 4))
        f = self.marco_form
        f.columnconfigure(1, weight=1)
        tk.Label(f, text="Sitio").grid(row=0, column=0, sticky="w")
        self.ent_sitio = tk.Entry(f)
        self.ent_sitio.grid(row=0, column=1, columnspan=2, sticky="ew", pady=2)
        tk.Label(f, text="Usuario").grid(row=1, column=0, sticky="w")
        self.ent_usuario = tk.Entry(f)
        self.ent_usuario.grid(row=1, column=1, columnspan=2, sticky="ew", pady=2)
        tk.Label(f, text="Contraseña").grid(row=2, column=0, sticky="w")
        self.ent_clave = tk.Entry(f, show="*")          # oculta mientras se escribe
        self.ent_clave.grid(row=2, column=1, sticky="ew", pady=2)
        self.ent_clave.bind("<KeyRelease>", self.actualizar_medidor)
        self.var_mostrar = tk.IntVar(value=0)
        tk.Checkbutton(f, text="Mostrar", variable=self.var_mostrar,
                       command=self.alternar_mostrar).grid(row=2, column=2, padx=(6, 0))
        tk.Label(f, text="Generador").grid(row=3, column=0, sticky="w")
        gen = tk.Frame(f)
        gen.grid(row=3, column=1, columnspan=2, sticky="w", pady=2)
        tk.Label(gen, text="Largo").pack(side="left")
        self.var_largo = tk.StringVar(value="16")
        tk.Spinbox(gen, from_=generador.LARGO_MIN, to=generador.LARGO_MAX, width=4,
                   textvariable=self.var_largo).pack(side="left", padx=4)
        self.var_simbolos = tk.IntVar(value=1)
        tk.Checkbutton(gen, text="Símbolos", variable=self.var_simbolos).pack(side="left")
        tk.Button(gen, text="Generar", command=self.generar).pack(side="left", padx=6)

        self.lbl_medidor = tk.Label(self.raiz, text="", justify="left", anchor="w")
        self.lbl_medidor.pack(fill="x", padx=14, pady=4)

        botones = tk.Frame(self.raiz)
        botones.pack(pady=2)
        self.btn_guardar = tk.Button(botones, text="Guardar cuenta", command=self.guardar_cuenta)
        self.btn_guardar.pack(side="left", padx=4)
        self.btn_cancelar = tk.Button(botones, text="Cancelar edición",
                                      command=self.limpiar_formulario, state="disabled")
        self.btn_cancelar.pack(side="left", padx=4)

        # Lista con búsqueda
        marco_lista = tk.LabelFrame(self.raiz, text="Cuentas guardadas", padx=10, pady=8)
        marco_lista.pack(fill="both", expand=True, padx=12, pady=6)
        fila = tk.Frame(marco_lista)
        fila.pack(fill="x")
        tk.Label(fila, text="Buscar").pack(side="left")
        self.var_busqueda = tk.StringVar()
        self.var_busqueda.trace_add("write", lambda *args: self.refrescar_lista())
        tk.Entry(fila, textvariable=self.var_busqueda).pack(side="left", fill="x", expand=True, padx=6)
        cuerpo = tk.Frame(marco_lista)
        cuerpo.pack(fill="both", expand=True, pady=4)
        barra = tk.Scrollbar(cuerpo)
        barra.pack(side="right", fill="y")
        self.lista = tk.Listbox(cuerpo, height=6, exportselection=False, yscrollcommand=barra.set)
        self.lista.pack(side="left", fill="both", expand=True)
        barra.config(command=self.lista.yview)
        self.lista.bind("<Double-Button-1>", lambda e: self.copiar_clave())
        acciones = tk.Frame(marco_lista)
        acciones.pack()
        tk.Button(acciones, text="Copiar clave", command=self.copiar_clave).pack(side="left", padx=2)
        tk.Button(acciones, text="Copiar usuario", command=self.copiar_usuario).pack(side="left", padx=2)
        tk.Button(acciones, text="Mostrar", command=self.mostrar_cuenta).pack(side="left", padx=2)
        tk.Button(acciones, text="Editar", command=self.editar_cuenta).pack(side="left", padx=2)
        tk.Button(acciones, text="Eliminar", command=self.eliminar_cuenta).pack(side="left", padx=2)

        self.lbl_info = tk.Label(self.raiz, text="", fg="gray", anchor="w", wraplength=520, justify="left")
        self.lbl_info.pack(fill="x", padx=14, pady=(0, 8))
        self.refrescar_lista()

    def alternar_mostrar(self):
        self.ent_clave.config(show="" if self.var_mostrar.get() else "*")

    def actualizar_medidor(self, evento=None):
        clave = self.ent_clave.get()
        if clave == "":
            self.lbl_medidor.config(text="")
            return
        veredicto = "FUERTE" if self.red.predecir(caracteristicas(clave)) == 1 else "DÉBIL"
        texto = ("Red neuronal: " + veredicto + "\n"
                 "Combinaciones: " + format(combinaciones(clave), ",") + "\n"
                 "Prob. de adivinarla: " + format(probabilidad_adivinar(clave), ".2e") + "\n"
                 "Fuerza bruta: " + tiempo_fuerza_bruta(clave) + "\n"
                 "Binario (3 primeros caracteres): " + a_binario(clave[:3]))
        faltan = faltantes(clave)
        if faltan:
            texto += "\nTe falta: " + ", ".join(faltan)
        self.lbl_medidor.config(text=texto)

    def generar(self):
        try:
            largo = int(self.var_largo.get())
            simbolos = bool(self.var_simbolos.get())
            clave = generador.generar(largo, simbolos)
        except ValueError:
            messagebox.showwarning("Largo no válido",
                "El largo debe ser un número entre %d y %d." % (generador.LARGO_MIN, generador.LARGO_MAX))
            return
        self.ent_clave.delete(0, tk.END)
        self.ent_clave.insert(0, clave)
        self.actualizar_medidor()
        grupos = generador.clases(simbolos)
        validas = generador.cantidad_validas(largo, grupos)
        porcentaje = 100 * generador.proporcion_validas(largo, grupos)
        self.aviso("Clave generada (marca «Mostrar» para verla). Inclusión-exclusión: de las "
                   + format(sum(len(g) for g in grupos) ** largo, ",") + " claves posibles de ese largo, "
                   + format(validas, ",") + " (" + format(porcentaje, ".1f")
                   + " %) usan las " + str(len(grupos)) + " clases de caracteres.")

    def limpiar_formulario(self):
        self.editando = None
        self.ent_sitio.delete(0, tk.END)
        self.ent_usuario.delete(0, tk.END)
        self.ent_clave.delete(0, tk.END)
        self.var_mostrar.set(0)
        self.alternar_mostrar()
        self.lbl_medidor.config(text="")
        self.marco_form.config(text="Nueva cuenta")
        self.btn_guardar.config(text="Guardar cuenta")
        self.btn_cancelar.config(state="disabled")

    def guardar_cuenta(self):
        sitio = self.ent_sitio.get().strip()
        usuario = self.ent_usuario.get().strip()
        clave = normalizar(self.ent_clave.get())
        if sitio == "" or clave == "":
            messagebox.showwarning("Faltan datos", "Completa sitio y contraseña.")
            return
        if not caracteres_validos(clave):
            messagebox.showwarning("Carácter no permitido", "Usa solo caracteres del alfabeto permitido.")
            return
        # Clave débil: la red neuronal ya no solo informa, también advierte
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
        self.limpiar_formulario()
        self.refrescar_lista()
        self.aviso(mensaje)

    # ---------- Lista de cuentas ----------
    def refrescar_lista(self):
        self.indices = gestor.buscar(self.datos, self.var_busqueda.get())
        self.lista.delete(0, tk.END)
        for i in self.indices:
            cuenta = self.datos["cuentas"][i]
            texto = cuenta["sitio"] + (" - " + cuenta["usuario"] if cuenta["usuario"] else "")
            self.lista.insert(tk.END, texto)

    def cuenta_seleccionada(self):
        seleccion = self.lista.curselection()
        if not seleccion:
            self.aviso("Selecciona una cuenta de la lista.")
            return None
        return self.indices[seleccion[0]]

    def mostrar_cuenta(self):
        i = self.cuenta_seleccionada()
        if i is None:
            return
        cuenta = self.datos["cuentas"][i]
        original = gestor.obtener_clave(self.datos, i, self.clave_maestra)
        messagebox.showinfo(cuenta["sitio"], "Usuario: " + cuenta["usuario"] + "\nContraseña: " + original)

    def editar_cuenta(self):
        i = self.cuenta_seleccionada()
        if i is None:
            return
        cuenta = self.datos["cuentas"][i]
        self.limpiar_formulario()
        self.editando = i
        self.ent_sitio.insert(0, cuenta["sitio"])
        self.ent_usuario.insert(0, cuenta["usuario"])
        self.ent_clave.insert(0, gestor.obtener_clave(self.datos, i, self.clave_maestra))
        self.marco_form.config(text="Editando: " + cuenta["sitio"])
        self.btn_guardar.config(text="Actualizar cuenta")
        self.btn_cancelar.config(state="normal")
        self.actualizar_medidor()

    def eliminar_cuenta(self):
        i = self.cuenta_seleccionada()
        if i is None:
            return
        cuenta = self.datos["cuentas"][i]
        if not messagebox.askyesno("Eliminar cuenta",
                "¿Eliminar la cuenta de «" + cuenta["sitio"] + "»?\nEsta acción no se puede deshacer."):
            return
        self.limpiar_formulario()                   # los índices cambian al borrar
        eliminada = gestor.eliminar_cuenta(self.datos, i)
        if not self.guardar():
            self.datos["cuentas"].insert(i, eliminada)
            return
        self.refrescar_lista()
        self.aviso("Cuenta eliminada.")

    # ---------- Portapapeles ----------
    def copiar_clave(self):
        i = self.cuenta_seleccionada()
        if i is not None:
            self.copiar(gestor.obtener_clave(self.datos, i, self.clave_maestra), "Contraseña")

    def copiar_usuario(self):
        i = self.cuenta_seleccionada()
        if i is not None:
            self.copiar(self.datos["cuentas"][i]["usuario"], "Usuario")

    def copiar(self, texto, que):
        self.borrar_portapapeles()
        self.raiz.clipboard_clear()
        self.raiz.clipboard_append(texto)
        self._copiado = texto
        self._id_portapapeles = self.raiz.after(SEGUNDOS_PORTAPAPELES * 1000, self.borrar_portapapeles)
        self.aviso(que + " copiada. Se borrará del portapapeles en "
                   + str(SEGUNDOS_PORTAPAPELES) + " segundos.")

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
        top = tk.Toplevel(self.raiz)
        top.title("Cambiar clave maestra")
        top.transient(self.raiz)
        top.resizable(False, False)
        entradas = []
        for etiqueta in ("Clave actual", "Clave nueva", "Confirmar clave nueva"):
            tk.Label(top, text=etiqueta).pack(padx=24, pady=(10, 0), anchor="w")
            e = tk.Entry(top, show="*", width=32)
            e.pack(padx=24)
            entradas.append(e)

        def aceptar():
            actual, nueva, confirma = [normalizar(e.get()) for e in entradas]
            if nueva != confirma:
                messagebox.showwarning("No coinciden", "La clave nueva y su confirmación no son iguales.", parent=top)
                return
            if actual != self.clave_maestra:
                messagebox.showwarning("Clave incorrecta", "La clave actual no es correcta.", parent=top)
                return
            anteriores = ([dict(c) for c in self.datos["cuentas"]], self.datos["maestra"])
            try:
                gestor.cambiar_maestra(self.datos, actual, nueva)
            except ValueError as error:
                messagebox.showwarning("No se pudo cambiar", str(error), parent=top)
                return
            if not self.guardar():
                self.datos["cuentas"], self.datos["maestra"] = anteriores
                return
            self.clave_maestra = nueva
            top.destroy()
            self.aviso("Clave maestra cambiada; todas las cuentas se volvieron a cifrar.")

        tk.Button(top, text="Cambiar", command=aceptar).pack(pady=14)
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
        self.aviso("Respaldo guardado. Contiene tus contraseñas cifradas: guárdalo en un lugar seguro.")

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
