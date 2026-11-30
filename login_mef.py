"""login_mef.py - Máquina de estados finitos
Controla el acceso y bloquea tras tres intentos fallidos.
"""

class LoginMEF:
    TRANSICIONES = {
        ("INICIO", "ok"): "ACCESO",
        ("INICIO", "mal"): "FALLO_1",
        ("FALLO_1", "ok"): "ACCESO",
        ("FALLO_1", "mal"): "FALLO_2",
        ("FALLO_2", "ok"): "ACCESO",
        ("FALLO_2", "mal"): "BLOQUEADO",
    }

    def __init__(self):
        self.estado = "INICIO"

    def procesar(self, correcto):
        # Estados finales: no cambian más
        if self.estado in ("ACCESO", "BLOQUEADO"):
            return self.estado
        evento = "ok" if correcto else "mal"
        self.estado = self.TRANSICIONES[(self.estado, evento)]
        return self.estado
