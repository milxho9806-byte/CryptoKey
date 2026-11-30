"""fortaleza.py - Conteo y probabilidades
Regla del producto (n^L), probabilidad clásica y tiempo de fuerza bruta.
"""

from reglas import MINUS, MAYUS, DIGITOS, SIMBOLOS


def tamano_alfabeto(clave):
    c = set(clave)
    n = 0
    if c & set(MINUS):
        n += len(MINUS)
    if c & set(MAYUS):
        n += len(MAYUS)
    if c & set(DIGITOS):
        n += len(DIGITOS)
    if c & set(SIMBOLOS):
        n += len(SIMBOLOS)
    return n


def combinaciones(clave):
    # Regla del producto: n * n * ... * n (largo veces) = n ** largo
    if len(clave) == 0:        # sin posiciones no hay claves posibles
        return 0
    return tamano_alfabeto(clave) ** len(clave)


def probabilidad_adivinar(clave):
    # Un solo intento al azar: casos favorables (1) / casos posibles
    total = combinaciones(clave)
    if total == 0:
        return 0.0
    return 1 / total


def tiempo_fuerza_bruta(clave, intentos_por_seg=1_000_000_000):
    segundos = combinaciones(clave) / intentos_por_seg
    if segundos < 1:
        return "menos de 1 segundo"
    if segundos < 60:
        return f"{segundos:.0f} segundos"
    if segundos < 3600:
        return f"{segundos / 60:.0f} minutos"
    if segundos < 86400:
        return f"{segundos / 3600:.0f} horas"
    if segundos < 31536000:
        return f"{segundos / 86400:.0f} días"
    return f"{segundos / 31536000:.2e} años"
