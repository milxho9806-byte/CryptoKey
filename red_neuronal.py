"""red_neuronal.py - Redes neuronales y funciones
Perceptrón con función de activación escalón para clasificar claves.
"""

from reglas import analizar


def caracteristicas(clave):
    # Convierte la clave en 3 números entre 0 y 1
    if len(clave) == 0:
        return [0.0, 0.0, 0.0]
    a = analizar(clave)
    tipos = int(a["minus"]) + int(a["mayus"]) + int(a["digito"]) + int(a["simbolo"])
    largo = min(len(clave), 16) / 16
    variedad = tipos / 4
    unicos = len(set(clave)) / len(clave)
    return [largo, variedad, unicos]


class Perceptron:
    def __init__(self, n_entradas, tasa=0.1):
        self.pesos = [0.0] * n_entradas
        self.sesgo = 0.0
        self.tasa = tasa

    def activacion(self, x):
        # Función escalón: 1 si x >= 0, 0 en otro caso
        return 1 if x >= 0 else 0

    def predecir(self, entrada):
        suma = self.sesgo
        for i in range(len(entrada)):
            suma += self.pesos[i] * entrada[i]
        return self.activacion(suma)

    def entrenar(self, datos, epocas=500):
        for _ in range(epocas):
            errores = 0
            for entrada, esperado in datos:
                error = esperado - self.predecir(entrada)
                if error != 0:
                    for i in range(len(entrada)):
                        self.pesos[i] += self.tasa * error * entrada[i]
                    self.sesgo += self.tasa * error
                    errores += 1
            if errores == 0:       # ya clasifica todo bien
                break


DEBILES = ["123456", "password", "abc123", "qwerty", "admin", "12345678",
           "juan2020", "hola1234", "aaaaaaaa", "111111", "lima2024", "contrasena"]
FUERTES = ["Xk9#mP2$vL7!", "Tr0ub4dor&3x", "N3v3r$Gonna.Giv3", "c4Fe-Lima_2026!",
           "Zq8!rT5@wB1#", "Mx7&pL2#qR9!", "H0la-Mundo_77!", "Un1v3rs1dad#2026"]


def crear_red():
    datos = []
    for clave in DEBILES:
        datos.append((caracteristicas(clave), 0))
    for clave in FUERTES:
        datos.append((caracteristicas(clave), 1))
    red = Perceptron(3)
    red.entrenar(datos)
    return red
