"""interfaz.py - Interfaz gráfica (Tkinter)
Integra todos los módulos. Es el archivo que se ejecuta: python interfaz.py
"""

import tkinter as tk
from tkinter import messagebox

import almacen
from reglas import analizar, faltantes, caracteres_validos
from cifrado import cifrar, descifrar
from codificacion import hash_simple, a_binario
from fortaleza import combinaciones, probabilidad_adivinar, tiempo_fuerza_bruta
from login_mef import LoginMEF
from red_neuronal import crear_red, caracteristicas


class App:
    def __init__(self, raiz):
        self.raiz = raiz
        self.raiz.title("Gestor de contraseñas seguro")
        self.raiz.geometry("480x600")
        self.datos = almacen.cargar()
        self.mef = LoginMEF()
        self.red = crear_red()
        self.clave_maestra = ""
        self.pantalla_login()

    def limpiar(self):
        for w in self.raiz.winfo_children():
            w.destroy()

    # ---------- Pantalla 1: login ----------
    def pantalla_login(self):
        self.limpiar()
        primera_vez = self.datos["maestra"] is None
        titulo = "Crea tu clave maestra" if primera_vez else "Ingresa tu clave maestra"
        tk.Label(self.raiz, text=titulo, font=("Arial", 14, "bold")).pack(pady=20)
        self.ent_maestra = tk.Entry(self.raiz, show="*", width=30)
        self.ent_maestra.pack(pady=5)
        self.btn_entrar = tk.Button(self.raiz, text="Continuar", command=self.validar_login)
        self.btn_entrar.pack(pady=10)
        self.lbl_estado = tk.Label(self.raiz, text="Estado: " + self.mef.estado)
        self.lbl_estado.pack()

    def validar_login(self):
        clave = self.ent_maestra.get()
        if self.datos["maestra"] is None:          # primera vez: se crea
            if not caracteres_validos(clave) or not analizar(clave)["cumple"]:
                messagebox.showwarning("Clave débil",
                    "Te falta: " + ", ".join(faltantes(clave)) +
                    "\n(usa solo letras, números y símbolos permitidos)")
                return
            self.datos["maestra"] = hash_simple(clave)
            almacen.guardar(self.datos)
            self.clave_maestra = clave
            self.pantalla_principal()
            return
        correcto = hash_simple(clave) == self.datos["maestra"]
        estado = self.mef.procesar(correcto)
        self.lbl_estado.config(text="Estado: " + estado)
        if estado == "ACCESO":
            self.clave_maestra = clave
            self.pantalla_principal()
        elif estado == "BLOQUEADO":
            self.btn_entrar.config(state="disabled")
            messagebox.showerror("Bloqueado", "Demasiados intentos fallidos.")

    # ---------- Pantalla 2: gestor ----------
    def pantalla_principal(self):
        self.limpiar()
        tk.Label(self.raiz, text="Nueva cuenta", font=("Arial", 13, "bold")).pack(pady=8)
        tk.Label(self.raiz, text="Sitio").pack()
        self.ent_sitio = tk.Entry(self.raiz, width=30)
        self.ent_sitio.pack()
        tk.Label(self.raiz, text="Usuario").pack()
        self.ent_usuario = tk.Entry(self.raiz, width=30)
        self.ent_usuario.pack()
        tk.Label(self.raiz, text="Contraseña").pack()
        self.ent_clave = tk.Entry(self.raiz, width=30)
        self.ent_clave.pack()
        self.ent_clave.bind("<KeyRelease>", self.actualizar_medidor)
        self.lbl_medidor = tk.Label(self.raiz, text="", justify="left")
        self.lbl_medidor.pack(pady=6)
        tk.Button(self.raiz, text="Guardar cuenta", command=self.guardar_cuenta).pack()
        tk.Label(self.raiz, text="Cuentas guardadas", font=("Arial", 13, "bold")).pack(pady=8)
        self.lista = tk.Listbox(self.raiz, width=40, height=6)
        self.lista.pack()
        tk.Button(self.raiz, text="Mostrar contraseña", command=self.mostrar_cuenta).pack(pady=6)
        self.refrescar_lista()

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

    def guardar_cuenta(self):
        sitio = self.ent_sitio.get()
        usuario = self.ent_usuario.get()
        clave = self.ent_clave.get()
        if sitio == "" or clave == "":
            messagebox.showwarning("Faltan datos", "Completa sitio y contraseña.")
            return
        if not caracteres_validos(clave):
            messagebox.showwarning("Carácter no permitido", "Usa solo caracteres del alfabeto permitido.")
            return
        cifrada = cifrar(clave, self.clave_maestra)
        self.datos["cuentas"].append({"sitio": sitio, "usuario": usuario, "clave": cifrada})
        almacen.guardar(self.datos)
        self.ent_sitio.delete(0, tk.END)
        self.ent_usuario.delete(0, tk.END)
        self.ent_clave.delete(0, tk.END)
        self.lbl_medidor.config(text="")
        self.refrescar_lista()

    def refrescar_lista(self):
        self.lista.delete(0, tk.END)
        for cuenta in self.datos["cuentas"]:
            self.lista.insert(tk.END, cuenta["sitio"] + " - " + cuenta["usuario"])

    def mostrar_cuenta(self):
        seleccion = self.lista.curselection()
        if not seleccion:
            return
        cuenta = self.datos["cuentas"][seleccion[0]]
        original = descifrar(cuenta["clave"], self.clave_maestra)
        messagebox.showinfo(cuenta["sitio"], "Contraseña: " + original)


if __name__ == "__main__":
    raiz = tk.Tk()
    App(raiz)
    raiz.mainloop()
