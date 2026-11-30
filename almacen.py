"""almacen.py - Persistencia
Guarda y carga la bóveda (hash de la clave maestra, cuentas cifradas y estado
del login) en JSON. El guardado es atómico y deja una copia .bak, para que un
cierre inesperado no corrompa los datos.
"""

import json
import os
import shutil
import sys


def _carpeta():
    # Empaquetado con PyInstaller (--onefile) el código se descomprime en una
    # carpeta temporal: la bóveda debe vivir junto al .exe para no perderse.
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


ARCHIVO = os.path.join(_carpeta(), "boveda.json")


class BovedaCorrupta(Exception):
    """El archivo existe pero no se puede leer o no tiene el formato esperado."""

    def __init__(self, ruta, hay_respaldo):
        super().__init__("Bóveda dañada: " + ruta)
        self.ruta = ruta
        self.hay_respaldo = hay_respaldo


def datos_vacios():
    return {"version": 2,
            "maestra": None,
            "cuentas": [],
            "seguridad": {"estado": "INICIO", "bloqueado_hasta": 0}}


def validar(datos):
    """Comprueba el formato y completa lo que falte (bóvedas de versiones
    anteriores no tenían 'seguridad'). Lanza ValueError si no es válida."""
    if not isinstance(datos, dict):
        raise ValueError("La bóveda debe ser un objeto JSON.")
    maestra = datos.get("maestra")
    if maestra is not None and not isinstance(maestra, str):
        raise ValueError("La clave maestra guardada no es válida.")
    cuentas = datos.get("cuentas", [])
    if not isinstance(cuentas, list):
        raise ValueError("La lista de cuentas no es válida.")
    for c in cuentas:
        if not (isinstance(c, dict) and all(isinstance(c.get(k), str)
                                             for k in ("sitio", "usuario", "clave"))):
            raise ValueError("Hay una cuenta con formato incorrecto.")
    seg = datos.get("seguridad", {})
    if not isinstance(seg, dict):
        raise ValueError("El estado de seguridad no es válido.")
    estado = seg.get("estado", "INICIO")
    hasta = seg.get("bloqueado_hasta", 0)
    if not isinstance(estado, str) or isinstance(hasta, bool) or not isinstance(hasta, (int, float)):
        raise ValueError("El estado de seguridad no es válido.")
    return {"version": 2, "maestra": maestra, "cuentas": cuentas,
            "seguridad": {"estado": estado, "bloqueado_hasta": hasta}}


def _leer(ruta):
    with open(ruta, "r", encoding="utf-8") as f:
        return validar(json.load(f))


def cargar(ruta=None):
    ruta = ruta or ARCHIVO
    if not os.path.exists(ruta):
        return datos_vacios()
    try:
        return _leer(ruta)
    except (ValueError, OSError):      # JSON inválido (ValueError) o ilegible
        raise BovedaCorrupta(ruta, os.path.exists(ruta + ".bak"))


def guardar(datos, ruta=None):
    ruta = ruta or ARCHIVO
    temporal = ruta + ".tmp"
    with open(temporal, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    if os.path.exists(ruta):
        shutil.copy2(ruta, ruta + ".bak")      # copia de seguridad previa
    os.replace(temporal, ruta)                 # reemplazo atómico


def restaurar_respaldo(ruta=None):
    """Recupera la bóveda desde la copia .bak (conserva el archivo dañado)."""
    ruta = ruta or ARCHIVO
    _leer(ruta + ".bak")                       # falla si el respaldo también está mal
    if os.path.exists(ruta):
        shutil.copy2(ruta, ruta + ".corrupta")
    shutil.copy2(ruta + ".bak", ruta)


def exportar(destino, ruta=None):
    ruta = ruta or ARCHIVO
    if not os.path.exists(ruta):
        raise ValueError("Todavía no hay datos que respaldar.")
    shutil.copy2(ruta, destino)


def leer_respaldo(origen):
    """Lee y valida un archivo de respaldo. Lanza ValueError si no sirve."""
    try:
        return _leer(origen)
    except OSError as e:
        raise ValueError("No se pudo leer el archivo: " + str(e))
