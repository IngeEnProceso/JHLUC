"""Pruebas aisladas del controlador sin tener que abrir la ventana SDL."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

from structures import ColaCircular


def extraer_funciones(*nombres):
    arbol = ast.parse((Path(__file__).resolve().parents[1] / "main.py").read_text())
    nodos = [n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name in nombres]
    if len(nodos) != len(nombres):
        raise AssertionError("No se encontraron todas las funciones de control")
    espacio = {}
    exec(compile(ast.Module(body=nodos, type_ignores=[]), "main.py", "exec"), espacio)
    return espacio


class SonidoFalso:
    def __init__(self):
        self.detenciones = 0

    def stop(self):
        self.detenciones += 1


class TestControles(unittest.TestCase):
    def setUp(self):
        funciones = extraer_funciones("ejecutar_accion", "controles_libres", "reiniciar_turno")
        self.ns = funciones
        self.cola = ColaCircular()
        self.cola.encolar("Bacardi")
        self.cola.encolar("Limones")
        self.cola.siguiente()
        self.ns.update({
            "animacion_vertido": None,
            "animacion_batido": None,
            "animacion_servir": None,
            "animacion_reaccion": None,
            "servicio_completado": False,
            "mezcla_batida": False,
            "mezcla": [],
            "cola_bebidas": self.cola,
            "primera_bebida": self.cola.frente.anterior,
            "coctelera_x": 820,
            "COCTELERA_X_INICIAL": 573,
            "puntuacion_ultima_mezcla": 22,
            "botones": {"echar": 1, "batir": 2, "servir": 3},
            "botones_pulsados_hasta": {"echar": 0, "batir": 0, "servir": 0},
            "BOTON_PRESION_MS": 170,
            "pygame": SimpleNamespace(time=SimpleNamespace(get_ticks=lambda: 1000)),
            "echar_ingrediente": lambda: self.ns["mezcla"].append("Limones"),
            "iniciar_batido": lambda: self.ns.__setitem__("animacion_batido", 1000),
            "iniciar_servir": lambda: self.ns.__setitem__("animacion_servir", {"inicio": 1000}),
            "sonido_vertido": SonidoFalso(),
            "sonido_batido": SonidoFalso(),
            "sonido_servir": SonidoFalso(),
        })

    def test_validaciones_y_pulsacion_visual(self):
        self.assertFalse(self.ns["ejecutar_accion"]("batir"))
        self.assertFalse(self.ns["ejecutar_accion"]("servir"))
        self.assertTrue(self.ns["ejecutar_accion"]("echar"))
        self.assertEqual(self.ns["mezcla"], ["Limones"])
        self.assertEqual(self.ns["botones_pulsados_hasta"]["echar"], 1170)
        self.assertTrue(self.ns["ejecutar_accion"]("batir"))
        self.assertFalse(self.ns["ejecutar_accion"]("echar"))
        self.ns["animacion_batido"] = None
        self.ns["mezcla_batida"] = True
        self.assertTrue(self.ns["ejecutar_accion"]("servir"))
        self.assertFalse(self.ns["ejecutar_accion"]("echar"))

    def test_escape_solo_despues_de_reaccion(self):
        self.assertFalse(self.ns["reiniciar_turno"]())
        self.ns["mezcla"].extend(["Bacardi", "TasaHielo"])
        self.ns["mezcla_batida"] = True
        self.ns["servicio_completado"] = True
        self.ns["animacion_reaccion"] = SimpleNamespace(terminada=lambda ahora: False)
        self.assertFalse(self.ns["reiniciar_turno"]())
        self.assertEqual(self.ns["mezcla"], ["Bacardi", "TasaHielo"])
        self.ns["animacion_reaccion"] = SimpleNamespace(terminada=lambda ahora: True)
        self.assertTrue(self.ns["reiniciar_turno"]())
        self.assertEqual(self.ns["mezcla"], [])
        self.assertIsNone(self.ns["animacion_reaccion"])
        self.assertFalse(self.ns["mezcla_batida"])
        self.assertFalse(self.ns["servicio_completado"])
        self.assertEqual(self.ns["coctelera_x"], 573)
        self.assertIs(self.cola.frente, self.ns["primera_bebida"])
        for sonido in ("sonido_vertido", "sonido_batido", "sonido_servir"):
            self.assertEqual(self.ns[sonido].detenciones, 1)

    def test_pausar_reanudar_no_reinicia_mezcla(self):
        espacio = extraer_funciones("alternar_musica")
        eventos = []
        musica_falsa = SimpleNamespace(
            pause=lambda: eventos.append("pause"),
            unpause=lambda: eventos.append("unpause"))
        espacio.update({
            "musica_pausada": False,
            "cancion_pendiente": False,
            "musica_cargada": True,
            "ritmo_musical": SimpleNamespace(pausar=lambda t: None, reanudar=lambda t: None),
            "pygame": SimpleNamespace(mixer=SimpleNamespace(music=musica_falsa), time=SimpleNamespace(get_ticks=lambda: 1000)),
            "reproducir_siguiente": lambda: eventos.append("siguiente"),
        })
        self.ns["mezcla"].append("Cachaza")
        espacio["alternar_musica"]()
        self.assertTrue(espacio["musica_pausada"])
        espacio["alternar_musica"]()
        self.assertFalse(espacio["musica_pausada"])
        self.assertEqual(eventos, ["pause", "unpause"])
        self.assertEqual(self.ns["mezcla"], ["Cachaza"])


if __name__ == "__main__":
    unittest.main()
