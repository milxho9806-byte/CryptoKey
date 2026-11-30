"""codificacion.py - Codificación y funciones
Conversión a binario y función hash de 32 bits.
"""

def a_binario(texto):
    # Cada carácter -> su código numérico -> 8 bits
    return " ".join(format(ord(c), "08b") for c in texto)


def hash_simple(texto):
    # Función hash: texto -> número fijo de 32 bits (en hexadecimal)
    h = 5381
    for c in texto:
        h = (h * 33 + ord(c)) % (2 ** 32)
    return format(h, "08x")
