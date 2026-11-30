"""Pruebas automáticas de los módulos. Ejecutar con: python -m unittest -v"""

import json
import os
import tempfile
import unittest
from itertools import product

import almacen
import generador
import gestor
from cifrado import (cifrar, descifrar, rsa_claves,
                     rsa_cifrar_numero, rsa_descifrar_numero)
from codificacion import a_binario, hash_simple
from fortaleza import combinaciones, probabilidad_adivinar, tiempo_fuerza_bruta
from login_mef import LoginMEF, SEGUNDOS_BLOQUEO
from red_neuronal import DEBILES, FUERTES, caracteristicas, crear_red
from reglas import (ALFABETO, CLASES, analizar, caracteres_validos,
                    faltantes, normalizar)


class TestReglas(unittest.TestCase):
    def test_alfabeto_tiene_109_caracteres(self):
        self.assertEqual([len(c) for c in CLASES], [33, 33, 10, 33])
        self.assertEqual(len(ALFABETO), 109)
        self.assertEqual(len(set(ALFABETO)), 109)

    def test_clave_valida(self):
        self.assertTrue(analizar("Hola2026!")["cumple"])

    def test_faltantes(self):
        self.assertEqual(
            faltantes("hola"),
            ["al menos 8 caracteres", "una mayúscula", "un número", "un símbolo"])

    def test_caracteres_validos(self):
        self.assertTrue(caracteres_validos("Abc123!"))
        self.assertTrue(caracteres_validos("Contraseña con espacio/Ñ"))
        self.assertTrue(caracteres_validos("Él-dijo: \"sí\" ~ ^ | < > ' \\ `"))
        self.assertFalse(caracteres_validos("Clave¡"))
        self.assertFalse(caracteres_validos("Clave€"))

    def test_normalizar_une_la_tilde(self):
        descompuesta = "a\u0301"                     # 'a' + tilde combinante
        self.assertFalse(caracteres_validos(descompuesta))
        self.assertTrue(caracteres_validos(normalizar(descompuesta)))


class TestFortaleza(unittest.TestCase):
    def test_combinaciones(self):
        self.assertEqual(combinaciones("hola"), 33 ** 4)
        self.assertEqual(combinaciones("Ab1!"), 109 ** 4)

    def test_probabilidad(self):
        self.assertAlmostEqual(probabilidad_adivinar("hola"), 1 / 33 ** 4)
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


    def test_restaurar_estado_guardado(self):
        m = LoginMEF("FALLO_2")
        self.assertEqual(m.procesar(False), "BLOQUEADO")

    def test_estado_invalido_o_acceso_se_trata_como_inicio(self):
        self.assertEqual(LoginMEF("ACCESO").estado, "INICIO")
        self.assertEqual(LoginMEF("cualquier cosa").estado, "INICIO")

    def test_liberar_solo_desde_bloqueado(self):
        m = LoginMEF("FALLO_1")
        m.liberar()
        self.assertEqual(m.estado, "FALLO_1")
        b = LoginMEF("BLOQUEADO")
        b.liberar()
        self.assertEqual(b.estado, "INICIO")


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


def boveda_con_cuentas(maestra="Maestra!9"):
    datos = almacen.datos_vacios()
    datos["maestra"] = gestor.hash_simple(maestra)
    gestor.agregar_cuenta(datos, "Gmail", "ana@correo.com", "Xk9#mP2$vL7!", maestra)
    gestor.agregar_cuenta(datos, "Banco", "ana", "Tr0ub4dor&3x", maestra)
    return datos


class TestBloqueoPersistente(unittest.TestCase):
    def test_el_estado_se_guarda_y_se_recupera(self):
        datos = almacen.datos_vacios()
        mef = gestor.restaurar_mef(datos, ahora=1000)
        gestor.registrar_intento(datos, mef, False, ahora=1000)
        gestor.registrar_intento(datos, mef, False, ahora=1001)
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "boveda.json")
            almacen.guardar(datos, ruta)
            recuperados = almacen.cargar(ruta)      # "cerrar y reabrir el programa"
        nueva = gestor.restaurar_mef(recuperados, ahora=1002)
        self.assertEqual(nueva.estado, "FALLO_2")
        self.assertEqual(gestor.registrar_intento(recuperados, nueva, False, ahora=1002), "BLOQUEADO")

    def test_bloqueo_se_libera_con_el_tiempo(self):
        datos = almacen.datos_vacios()
        mef = LoginMEF("FALLO_2")
        gestor.registrar_intento(datos, mef, False, ahora=1000)
        self.assertEqual(datos["seguridad"]["estado"], "BLOQUEADO")
        self.assertEqual(gestor.segundos_restantes(datos, ahora=1000), SEGUNDOS_BLOQUEO)
        # antes de tiempo sigue bloqueado
        self.assertEqual(gestor.restaurar_mef(datos, ahora=1000 + SEGUNDOS_BLOQUEO - 1).estado, "BLOQUEADO")
        # cumplido el tiempo vuelve a INICIO
        libre = gestor.restaurar_mef(datos, ahora=1000 + SEGUNDOS_BLOQUEO)
        self.assertEqual(libre.estado, "INICIO")
        self.assertEqual(datos["seguridad"]["estado"], "INICIO")

    def test_acceso_reinicia_el_contador(self):
        datos = almacen.datos_vacios()
        mef = gestor.restaurar_mef(datos)
        gestor.registrar_intento(datos, mef, False)
        self.assertEqual(datos["seguridad"]["estado"], "FALLO_1")
        self.assertEqual(gestor.registrar_intento(datos, mef, True), "ACCESO")
        self.assertEqual(datos["seguridad"]["estado"], "INICIO")

    def test_intentar_estando_bloqueado_no_alarga_el_castigo(self):
        datos = almacen.datos_vacios()
        mef = LoginMEF("FALLO_2")
        gestor.registrar_intento(datos, mef, False, ahora=1000)
        hasta = datos["seguridad"]["bloqueado_hasta"]
        self.assertEqual(gestor.registrar_intento(datos, mef, False, ahora=1100), "BLOQUEADO")
        self.assertEqual(datos["seguridad"]["bloqueado_hasta"], hasta)


class TestAlmacen(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.ruta = os.path.join(self.dir.name, "boveda.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_sin_archivo_devuelve_boveda_vacia(self):
        self.assertEqual(almacen.cargar(self.ruta), almacen.datos_vacios())

    def test_ida_y_vuelta_y_copia_bak(self):
        datos = boveda_con_cuentas()
        almacen.guardar(datos, self.ruta)
        self.assertEqual(almacen.cargar(self.ruta), datos)
        self.assertFalse(os.path.exists(self.ruta + ".bak"))
        almacen.guardar(datos, self.ruta)           # segundo guardado: queda la copia
        self.assertTrue(os.path.exists(self.ruta + ".bak"))
        self.assertFalse(os.path.exists(self.ruta + ".tmp"))

    def test_bovedas_antiguas_se_completan(self):
        with open(self.ruta, "w", encoding="utf-8") as f:
            json.dump({"maestra": "abc", "cuentas": []}, f)      # formato v1
        datos = almacen.cargar(self.ruta)
        self.assertEqual(datos["seguridad"], {"estado": "INICIO", "bloqueado_hasta": 0})

    def test_archivo_dañado_y_restauracion(self):
        datos = boveda_con_cuentas()
        almacen.guardar(datos, self.ruta)
        almacen.guardar(datos, self.ruta)
        with open(self.ruta, "w", encoding="utf-8") as f:
            f.write("{ esto no es json")
        with self.assertRaises(almacen.BovedaCorrupta) as ctx:
            almacen.cargar(self.ruta)
        self.assertTrue(ctx.exception.hay_respaldo)
        almacen.restaurar_respaldo(self.ruta)
        self.assertEqual(almacen.cargar(self.ruta), datos)
        self.assertTrue(os.path.exists(self.ruta + ".corrupta"))

    def test_formato_invalido_se_rechaza(self):
        for malo in ([], {"maestra": 5}, {"cuentas": "x"}, {"cuentas": [{"sitio": "a"}]},
                     {"seguridad": {"estado": 3}}):
            with self.assertRaises(ValueError):
                almacen.validar(malo)

    def test_exportar_e_importar(self):
        datos = boveda_con_cuentas()
        almacen.guardar(datos, self.ruta)
        copia = os.path.join(self.dir.name, "respaldo.json")
        almacen.exportar(copia, self.ruta)
        self.assertEqual(almacen.leer_respaldo(copia), datos)
        with self.assertRaises(ValueError):
            almacen.leer_respaldo(os.path.join(self.dir.name, "no_existe.json"))


class TestGestorCuentas(unittest.TestCase):
    M = "Maestra!9"

    def test_agregar_y_obtener(self):
        datos = boveda_con_cuentas()
        self.assertEqual(len(datos["cuentas"]), 2)
        self.assertNotEqual(datos["cuentas"][0]["clave"], "Xk9#mP2$vL7!")
        self.assertEqual(gestor.obtener_clave(datos, 0, self.M), "Xk9#mP2$vL7!")

    def test_eliminar_deja_una_cuenta(self):
        datos = boveda_con_cuentas()
        gestor.eliminar_cuenta(datos, 0)
        self.assertEqual([c["sitio"] for c in datos["cuentas"]], ["Banco"])

    def test_editar(self):
        datos = boveda_con_cuentas()
        gestor.editar_cuenta(datos, 1, "Banco Nuevo", "ana2", "Nueva#Clave12", self.M)
        self.assertEqual(datos["cuentas"][1]["sitio"], "Banco Nuevo")
        self.assertEqual(gestor.obtener_clave(datos, 1, self.M), "Nueva#Clave12")

    def test_guarda_claves_con_espacio_ñ_y_tildes(self):
        datos = boveda_con_cuentas()
        clave = "Señor Ángel/2026 'ok'"
        gestor.agregar_cuenta(datos, "Sitio", "u", clave, self.M)
        self.assertEqual(gestor.obtener_clave(datos, 2, self.M), clave)

    def test_buscar(self):
        datos = boveda_con_cuentas()
        self.assertEqual(gestor.buscar(datos, "gma"), [0])
        self.assertEqual(gestor.buscar(datos, "ANA"), [0, 1])      # usuario, sin distinguir mayúsculas
        self.assertEqual(gestor.buscar(datos, ""), [0, 1])
        self.assertEqual(gestor.buscar(datos, "zzz"), [])

    def test_clave_repetida(self):
        datos = boveda_con_cuentas()
        self.assertEqual(gestor.cuentas_con_misma_clave(datos, "Xk9#mP2$vL7!", self.M), ["Gmail"])
        self.assertEqual(gestor.cuentas_con_misma_clave(datos, "Xk9#mP2$vL7!", self.M, ignorar=0), [])
        self.assertEqual(gestor.cuentas_con_misma_clave(datos, "otra", self.M), [])


class TestCambioClaveMaestra(unittest.TestCase):
    def test_recifra_todas_las_cuentas(self):
        datos = boveda_con_cuentas("Maestra!9")
        antes = [c["clave"] for c in datos["cuentas"]]
        gestor.cambiar_maestra(datos, "Maestra!9", "Nueva*Maestra7")
        self.assertNotEqual(antes, [c["clave"] for c in datos["cuentas"]])
        self.assertEqual(gestor.obtener_clave(datos, 0, "Nueva*Maestra7"), "Xk9#mP2$vL7!")
        self.assertEqual(gestor.obtener_clave(datos, 1, "Nueva*Maestra7"), "Tr0ub4dor&3x")
        self.assertTrue(gestor.clave_maestra_correcta(datos, "Nueva*Maestra7"))
        self.assertFalse(gestor.clave_maestra_correcta(datos, "Maestra!9"))

    def test_clave_actual_incorrecta_no_cambia_nada(self):
        datos = boveda_con_cuentas("Maestra!9")
        copia = json.loads(json.dumps(datos))
        with self.assertRaises(ValueError):
            gestor.cambiar_maestra(datos, "Incorrecta!1", "Nueva*Maestra7")
        self.assertEqual(datos, copia)

    def test_clave_nueva_debil_no_cambia_nada(self):
        datos = boveda_con_cuentas("Maestra!9")
        copia = json.loads(json.dumps(datos))
        with self.assertRaises(ValueError):
            gestor.cambiar_maestra(datos, "Maestra!9", "hola")
        self.assertEqual(datos, copia)

    def test_problemas_clave_maestra(self):
        self.assertIsNone(gestor.problemas_clave_maestra("Maestra!9"))
        self.assertIn("Te falta", gestor.problemas_clave_maestra("hola"))
        self.assertIn("alfabeto", gestor.problemas_clave_maestra("Maestra!9€"))


class TestGenerador(unittest.TestCase):
    def test_mil_claves_cumplen_las_reglas(self):
        for i in range(1000):
            largo = 8 + i % 25
            clave = generador.generar(largo)
            self.assertEqual(len(clave), largo)
            self.assertTrue(analizar(clave)["cumple"], clave)
            self.assertTrue(set(clave) <= set(ALFABETO), clave)
            self.assertNotIn(" ", clave)

    def test_sin_simbolos(self):
        for _ in range(200):
            clave = generador.generar(12, simbolos=False)
            self.assertTrue(clave.isalnum(), clave)
            self.assertFalse(analizar(clave)["simbolo"])

    def test_largo_fuera_de_rango(self):
        for largo in (0, 7, 65):
            with self.assertRaises(ValueError):
                generador.generar(largo)

    def test_no_repite_siempre_la_misma_clave(self):
        self.assertEqual(len({generador.generar(16) for _ in range(50)}), 50)

    def test_inclusion_exclusion_coincide_con_fuerza_bruta(self):
        grupos = ("ab", "AB", "12", "!?")            # alfabeto reducido de 8 caracteres
        alfabeto = "".join(grupos)
        for largo in (4, 5, 6):
            bruto = sum(1 for t in product(alfabeto, repeat=largo)
                        if all(set(t) & set(g) for g in grupos))
            self.assertEqual(generador.cantidad_validas(largo, grupos), bruto, largo)

    def test_conteo_casos_triviales(self):
        grupos = ("ab", "AB", "12", "!?")
        self.assertEqual(generador.cantidad_validas(3, grupos), 0)   # no caben 4 clases en 3 posiciones
        self.assertEqual(generador.cantidad_validas(4, grupos), 2 ** 4 * 24)  # 4! ordenes * 2 opciones por clase

    def test_proporcion_crece_con_el_largo(self):
        p8, p12, p20 = (generador.proporcion_validas(n) for n in (8, 12, 20))
        self.assertTrue(0 < p8 < p12 < p20 < 1)


if __name__ == "__main__":
    unittest.main()
