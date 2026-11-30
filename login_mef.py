"""login_mef.py - Máquina de estados finitos
Controla el acceso y bloquea tras tres intentos fallidos.
El estado se puede guardar y recuperar (ver gestor.py), así que cerrar el
programa no reinicia el contador de intentos.
"""

# Tiempo que dura el bloqueo antes de permitir intentarlo otra vez
SEGUNDOS_BLOQUEO = 300   # 5 minutos


class LoginMEF:
    TRANSICIONES = {
        ("INICIO", "ok"): "ACCESO",
        ("INICIO", "mal"): "FALLO_1",
        ("FALLO_1", "ok"): "ACCESO",
        ("FALLO_1", "mal"): "FALLO_2",
        ("FALLO_2", "ok"): "ACCESO",
        ("FALLO_2", "mal"): "BLOQUEADO",
    }
    # Estados que tiene sentido guardar en disco (ACCESO es solo de la sesión)
    GUARDABLES = ("INICIO", "FALLO_1", "FALLO_2", "BLOQUEADO")

    def __init__(self, estado="INICIO"):
        # Un estado desconocido o ACCESO se trata como INICIO
        self.estado = estado if estado in self.GUARDABLES else "INICIO"

    def procesar(self, correcto):
        # Estados finales: no cambian más
        if self.estado in ("ACCESO", "BLOQUEADO"):
            return self.estado
        evento = "ok" if correcto else "mal"
        self.estado = self.TRANSICIONES[(self.estado, evento)]
        return self.estado

    def liberar(self):
        # Fin del bloqueo: BLOQUEADO vuelve a INICIO (único caso permitido)
        if self.estado == "BLOQUEADO":
            self.estado = "INICIO"
