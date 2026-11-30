"""cifrado.py - Estructuras algebraicas
Cifrado con suma y resta módulo n (grupo Z_n) y RSA demostrativo.
"""

from reglas import ALFABETO


def cifrar(texto, clave):
    n = len(ALFABETO)
    resultado = ""
    for i in range(len(texto)):
        pos_texto = ALFABETO.index(texto[i])
        pos_clave = ALFABETO.index(clave[i % len(clave)])
        resultado += ALFABETO[(pos_texto + pos_clave) % n]   # suma módulo n
    return resultado


def descifrar(texto, clave):
    n = len(ALFABETO)
    resultado = ""
    for i in range(len(texto)):
        pos_texto = ALFABETO.index(texto[i])
        pos_clave = ALFABETO.index(clave[i % len(clave)])
        resultado += ALFABETO[(pos_texto - pos_clave) % n]   # resta módulo n
    return resultado


# ---- Mejora opcional: RSA pequeño (solo demostrativo) ----
def rsa_claves():
    p, q = 61, 53
    n = p * q                     # 3233
    phi = (p - 1) * (q - 1)       # 3120
    e = 17                        # coprimo con phi
    d = pow(e, -1, phi)           # inverso multiplicativo de e módulo phi
    return (e, n), (d, n)


def rsa_cifrar_numero(m, clave_publica):
    e, n = clave_publica
    return pow(m, e, n)


def rsa_descifrar_numero(c, clave_privada):
    d, n = clave_privada
    return pow(c, d, n)
