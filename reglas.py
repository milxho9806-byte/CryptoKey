"""reglas.py - Lógica y conjuntos
Valida la contraseña con operaciones entre conjuntos y una conjunción lógica (AND).
"""

import unicodedata

# Alfabeto ampliado: incluye ñ, vocales con tilde, diéresis, el espacio y más
# símbolos, para poder guardar contraseñas reales de otros sitios.
MINUS = "abcdefghijklmnopqrstuvwxyzñáéíóúü"            # 33
MAYUS = "ABCDEFGHIJKLMNOPQRSTUVWXYZÑÁÉÍÓÚÜ"            # 33
DIGITOS = "0123456789"                                 # 10
SIMBOLOS = "!@#$%&*()-_=+[]{}.,;:?/\\'\"^~<>|` "         # 33 (incluye el espacio)
CLASES = (MINUS, MAYUS, DIGITOS, SIMBOLOS)
ALFABETO = MINUS + MAYUS + DIGITOS + SIMBOLOS          # 109 caracteres válidos


def normalizar(texto):
    # Une letra + tilde en un solo carácter (así "á" siempre es el mismo símbolo)
    return unicodedata.normalize("NFC", texto)


def caracteres_validos(texto):
    # Conjuntos: el texto es válido si su conjunto de caracteres
    # es subconjunto del alfabeto permitido
    return set(texto) <= set(ALFABETO)


def analizar(clave):
    c = set(clave)
    resultado = {}
    resultado["largo"] = len(clave) >= 8
    resultado["minus"] = len(c & set(MINUS)) > 0       # intersección no vacía
    resultado["mayus"] = len(c & set(MAYUS)) > 0
    resultado["digito"] = len(c & set(DIGITOS)) > 0
    resultado["simbolo"] = len(c & set(SIMBOLOS)) > 0
    # Lógica: conjunción (AND) de todas las condiciones
    resultado["cumple"] = (resultado["largo"] and resultado["minus"]
                           and resultado["mayus"] and resultado["digito"]
                           and resultado["simbolo"])
    return resultado


def faltantes(clave):
    a = analizar(clave)
    texto = {"largo": "al menos 8 caracteres", "minus": "una minúscula",
             "mayus": "una mayúscula", "digito": "un número",
             "simbolo": "un símbolo"}
    return [texto[k] for k in texto if not a[k]]
