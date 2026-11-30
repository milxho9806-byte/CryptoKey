"""Pruebas automáticas de los módulos. Ejecutar con: python -m unittest -v"""

import unittest

from cifrado import (cifrar, descifrar, rsa_claves,
                     rsa_cifrar_numero, rsa_descifrar_numero)
from codificacion import a_binario, hash_simple
from fortaleza import combinaciones, probabilidad_adivinar, tiempo_fuerza_bruta
from login_mef import LoginMEF
from red_neuronal import DEBILES, FUERTES, caracteristicas, crear_red
from reglas import ALFABETO, analizar, caracteres_validos, faltantes


class TestReglas(unittest.TestCase):
    def test_alfabeto_tiene_84_caracteres(self):
        self.assertEqual(len(ALFABETO), 84)
        self.assertEqual(len(set(ALFABETO)), 84)

    def test_clave_valida(self):
        self.assertTrue(analizar("Hola2026!")["cumple"])

    def test_faltantes(self):
        self.assertEqual(
            faltantes("hola"),
            ["al menos 8 caracteres", "una mayúscula", "un número", "un símbolo"])

    def test_caracteres_validos(self):
        self.assertTrue(caracteres_validos("Abc123!"))
        self.assertFalse(caracteres_validos("Abc 123"))
        self.assertFalse(caracteres_validos("Clave¡ñ"))


class TestFortaleza(unittest.TestCase):
    def test_combinaciones(self):
        self.assertEqual(combinaciones("hola"), 26 ** 4)
        self.assertEqual(combinaciones("Ab1!"), 84 ** 4)

    def test_probabilidad(self):
        self.assertAlmostEqual(probabilidad_adivinar("hola"), 1 / 26 ** 4)
        self.assertEqual(probabilidad_adivinar(""), 0.0)

    def test_tiempo(self):
        self.assertEqual(tiempo_fuerza_bruta("123456"), "menos de 1 segundo")
        self.assertIn("años", tiempo_fuerza_bruta("Xk9#mP2$vL7!"))


class TestLoginMEF(unittest.TestCase):
    def test_bloqueo_al_tercer_fallo(self):
        m = LoginMEF()
        estados = [m.procesar(False) for _ in range(4)]
        self.assertEqual(estados, ["FALLO_1", "FALLO_2", "BLOQUEADO", "BLOQUEADO"])

    def test_acceso_tras_un_fallo(self):
        m = LoginMEF()
        m.procesar(False)
        self.assertEqual(m.procesar(True), "ACCESO")

    def test_estado_final_no_cambia(self):
        m = LoginMEF()
        m.procesar(True)
        self.assertEqual(m.procesar(False), "ACCESO")


class TestCodificacion(unittest.TestCase):
    def test_binario(self):
        self.assertEqual(a_binario("A"), "01000001")
        self.assertEqual(a_binario("AB"), "01000001 01000010")

    def test_hash(self):
        self.assertEqual(len(hash_simple("cualquier texto largo")), 8)
        self.assertEqual(hash_simple("abc"), hash_simple("abc"))
        self.assertNotEqual(hash_simple("abc"), hash_simple("abd"))


class TestCifrado(unittest.TestCase):
    def test_ida_y_vuelta(self):
        c = cifrar("MiClave#2026", "Maestra!9")
        self.assertNotEqual(c, "MiClave#2026")
        self.assertEqual(descifrar(c, "Maestra!9"), "MiClave#2026")

    def test_clave_incorrecta_no_descifra(self):
        c = cifrar("MiClave#2026", "Maestra!9")
        self.assertNotEqual(descifrar(c, "Otra!Clave1"), "MiClave#2026")

    def test_rsa(self):
        pub, priv = rsa_claves()
        for m in (0, 1, 65, 1000, 3232):
            self.assertEqual(rsa_descifrar_numero(rsa_cifrar_numero(m, pub), priv), m)


class TestRedNeuronal(unittest.TestCase):
    def setUp(self):
        self.red = crear_red()

    def test_aprende_el_entrenamiento(self):
        for c in DEBILES:
            self.assertEqual(self.red.predecir(caracteristicas(c)), 0, c)
        for c in FUERTES:
            self.assertEqual(self.red.predecir(caracteristicas(c)), 1, c)

    def test_generaliza(self):
        self.assertEqual(self.red.predecir(caracteristicas("12345")), 0)
        self.assertEqual(self.red.predecir(caracteristicas("Qw3rty!Zx9")), 1)


if __name__ == "__main__":
    unittest.main()
