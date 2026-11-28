"""Pruebas de reglas de juego sin inicializar Pygame ni la interfaz."""
import unittest

from game import calcular_propiedades, calcular_puntuacion
from logica_reacciones import ETIQUETAS, elegir_reaccion


class TestResultadosDeMezclas(unittest.TestCase):
    def reaccion(self, receta, sobrebatido=False):
        ingredientes = [nombre for nombre in receta if nombre != "TasaHielo"]
        propiedades = calcular_propiedades(ingredientes)
        puntuacion = calcular_puntuacion(ingredientes, propiedades) if ingredientes else 0
        return elegir_reaccion(receta, propiedades, puntuacion, sobrebatido=sobrebatido)

    def test_todas_las_reacciones_tienen_receta(self):
        recetas = {
            "rayo": ["FourLoko", "SmirnoffTamarindo"],
            "fantasma": ["Cachaza", "buchana", "BlueLabel", "Nectar"],
            "explosion": ["Poker", "Cachaza"],
            "fuego": ["Bacardi", "Ron"],
            "congelado": ["CocaCola", "TasaHielo", "TasaHielo", "TasaHielo"],
            "vomito": ["Baileys", "Limones"],
            "desmayo": ["Cachaza", "Baileys"],
            "gusto": ["Bacardi", "CocaCola"],
            "celestial": ["Bacardi", "Ron", "CocaCola", "Limones"],
        }
        self.assertEqual(set(ETIQUETAS), set(recetas))
        for esperado, receta in recetas.items():
            with self.subTest(tipo=esperado):
                sobre = esperado == "explosion"
                self.assertEqual(self.reaccion(receta, sobrebatido=sobre), esperado)

    def test_solo_hielo_se_mantiene_determinista(self):
        self.assertEqual(self.reaccion(["TasaHielo"]), self.reaccion(["TasaHielo"]))

    def test_evaluacion_determinista(self):
        receta = ["Bacardi", "CocaCola", "Limones"]
        self.assertEqual(self.reaccion(receta), self.reaccion(receta))


if __name__ == "__main__":
    unittest.main()
