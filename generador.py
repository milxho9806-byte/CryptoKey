"""generador.py - Conteo (inclusión-exclusión) y contraseñas aleatorias
Genera claves con el módulo secrets (apto para seguridad; random no lo es) y
cuenta cuántas claves de un largo dado cumplen todas las reglas.
"""

import secrets
from itertools import combinations

from reglas import MINUS, MAYUS, DIGITOS, SIMBOLOS

LARGO_MIN = 8
LARGO_MAX = 64
# El espacio es válido al guardar una clave, pero no se genera: al inicio o al
# final suele ser un problema al copiar y pegar.
SIMBOLOS_GEN = SIMBOLOS.replace(" ", "")


def clases(simbolos=True):
    if simbolos:
        return (MINUS, MAYUS, DIGITOS, SIMBOLOS_GEN)
    return (MINUS, MAYUS, DIGITOS)


def generar(largo=16, simbolos=True):
    if not LARGO_MIN <= largo <= LARGO_MAX:
        raise ValueError(f"El largo debe estar entre {LARGO_MIN} y {LARGO_MAX}.")
    grupos = clases(simbolos)
    alfabeto = "".join(grupos)
    # Al menos un carácter de cada clase...
    resultado = [secrets.choice(g) for g in grupos]
    # ...y el resto sale del alfabeto completo
    while len(resultado) < largo:
        resultado.append(secrets.choice(alfabeto))
    # Se mezcla para que las posiciones de las clases no sean predecibles
    secrets.SystemRandom().shuffle(resultado)
    return "".join(resultado)


def cantidad_validas(largo, grupos=None):
    """Principio de inclusión-exclusión.
    N(L) = suma, sobre los subconjuntos S de clases, de (-1)^|S| * (n - tamaño de S)^L
    donde n es el tamaño del alfabeto y 'tamaño de S' la suma de los tamaños de
    las clases de S (las claves que NO usan ninguna clase de S)."""
    grupos = grupos or clases()
    n = sum(len(g) for g in grupos)
    total = 0
    for k in range(len(grupos) + 1):
        for S in combinations(grupos, k):
            quitados = sum(len(g) for g in S)
            total += (-1) ** k * (n - quitados) ** largo
    return total


def proporcion_validas(largo, grupos=None):
    grupos = grupos or clases()
    n = sum(len(g) for g in grupos)
    return cantidad_validas(largo, grupos) / n ** largo
