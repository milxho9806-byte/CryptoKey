"""almacen.py - Persistencia
Guarda y carga la bóveda (hash de la clave maestra y cuentas cifradas) en JSON.
"""

import json
import os

# La bóveda se guarda junto a este archivo, sin importar desde dónde se ejecute
ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "boveda.json")


def cargar():
    if not os.path.exists(ARCHIVO):
        return {"maestra": None, "cuentas": []}
    with open(ARCHIVO, "r", encoding="utf-8") as f:
        return json.load(f)


def guardar(datos):
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)
