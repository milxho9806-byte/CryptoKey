"""gestor.py - Lógica del gestor de contraseñas (sin interfaz)
Cuentas (agregar, editar, eliminar, buscar), cambio de clave maestra y estado
persistente del login. La interfaz solo llama a estas funciones, y por eso se
pueden probar sin abrir ninguna ventana.
"""

import math
import time

from cifrado import cifrar, descifrar
from codificacion import hash_simple
from login_mef import LoginMEF, SEGUNDOS_BLOQUEO
from reglas import analizar, faltantes, caracteres_validos


# ---------- Clave maestra ----------
def problemas_clave_maestra(clave):
    """Devuelve un texto con lo que falla, o None si la clave sirve."""
    if not caracteres_validos(clave):
        return "Usa solo caracteres del alfabeto permitido (letras, números y símbolos)."
    if not analizar(clave)["cumple"]:
        return "Te falta: " + ", ".join(faltantes(clave))
    return None


def clave_maestra_correcta(datos, clave):
    return datos["maestra"] is not None and hash_simple(clave) == datos["maestra"]


def cambiar_maestra(datos, actual, nueva):
    """Descifra todo con la clave vieja y vuelve a cifrar con la nueva.
    Cifrar y descifrar son operaciones inversas en el grupo (Z_n, +).
    No modifica nada si algo falla."""
    if not clave_maestra_correcta(datos, actual):
        raise ValueError("La clave maestra actual no es correcta.")
    problema = problemas_clave_maestra(nueva)
    if problema:
        raise ValueError(problema)
    nuevas = [cifrar(descifrar(c["clave"], actual), nueva) for c in datos["cuentas"]]
    for cuenta, cifrada in zip(datos["cuentas"], nuevas):
        cuenta["clave"] = cifrada
    datos["maestra"] = hash_simple(nueva)


# ---------- Bloqueo persistente ----------
def restaurar_mef(datos, ahora=None):
    """Crea la máquina de estados con el estado guardado. Si el bloqueo ya
    cumplió su tiempo, lo libera."""
    ahora = time.time() if ahora is None else ahora
    seg = datos["seguridad"]
    mef = LoginMEF(seg["estado"])
    if mef.estado == "BLOQUEADO" and ahora >= seg["bloqueado_hasta"]:
        mef.liberar()
        seg["estado"] = "INICIO"
        seg["bloqueado_hasta"] = 0
    return mef


def segundos_restantes(datos, ahora=None):
    ahora = time.time() if ahora is None else ahora
    return max(0, math.ceil(datos["seguridad"]["bloqueado_hasta"] - ahora))


def registrar_intento(datos, mef, correcto, ahora=None):
    """Procesa un intento de login y deja el nuevo estado en datos.
    Quien llama debe guardar la bóveda después."""
    ahora = time.time() if ahora is None else ahora
    seg = datos["seguridad"]
    if mef.estado == "BLOQUEADO":          # no se puede probar ni se alarga el castigo
        return "BLOQUEADO"
    estado = mef.procesar(correcto)
    if estado == "ACCESO":                 # el contador se reinicia al entrar
        seg["estado"] = "INICIO"
        seg["bloqueado_hasta"] = 0
    elif estado == "BLOQUEADO":
        seg["estado"] = "BLOQUEADO"
        seg["bloqueado_hasta"] = ahora + SEGUNDOS_BLOQUEO
    else:
        seg["estado"] = estado
    return estado


# ---------- Cuentas ----------
def agregar_cuenta(datos, sitio, usuario, clave, maestra):
    datos["cuentas"].append({"sitio": sitio.strip(), "usuario": usuario.strip(),
                             "clave": cifrar(clave, maestra)})


def editar_cuenta(datos, indice, sitio, usuario, clave, maestra):
    datos["cuentas"][indice] = {"sitio": sitio.strip(), "usuario": usuario.strip(),
                                "clave": cifrar(clave, maestra)}


def eliminar_cuenta(datos, indice):
    return datos["cuentas"].pop(indice)


def obtener_clave(datos, indice, maestra):
    return descifrar(datos["cuentas"][indice]["clave"], maestra)


def buscar(datos, texto):
    """Índices de las cuentas cuyo sitio o usuario contiene el texto."""
    texto = texto.strip().lower()
    return [i for i, c in enumerate(datos["cuentas"])
            if texto in c["sitio"].lower() or texto in c["usuario"].lower()]


def cuentas_con_misma_clave(datos, clave, maestra, ignorar=None):
    """Nombres de las cuentas que ya usan esta contraseña (reutilizarla es un riesgo)."""
    repetidas = []
    for i, c in enumerate(datos["cuentas"]):
        if i != ignorar and descifrar(c["clave"], maestra) == clave:
            repetidas.append(c["sitio"])
    return repetidas
