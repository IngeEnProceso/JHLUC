"""Regresión del árbol y de su conexión con el controlador real."""
import ast
from itertools import combinations_with_replacement, product
from pathlib import Path
from types import SimpleNamespace
import unittest

from structures import NodoDecision, ArbolBinarioDecision
from logica_reacciones import ARBOL_REACCIONES, ETIQUETAS, elegir_reaccion, estado_batido
from data.ingredientes import ingredientes
from game import calcular_propiedades, calcular_puntuacion


def referencia(mezcla, propiedades, puntuacion, sobrebatido=False):
    """Reglas del ZIP anterior, conservadas solo como oráculo de regresión."""
    if sobrebatido:
        return 'explosion'
    nombres = set(mezcla) - {'TasaHielo'}
    fuerza = propiedades['Fuerza']
    if not nombres:
        return 'congelado'
    if 'Baileys' in nombres and 'Limones' in nombres:
        return 'vomito'
    if mezcla.count('TasaHielo') >= 3 or propiedades['Frialdad'] >= 3.6:
        return 'congelado'
    if puntuacion >= 93.0:
        return 'celestial'
    if {'FourLoko', 'SmirnoffTamarindo'} <= nombres:
        return 'rayo'
    if {'Cachaza', 'buchana', 'BlueLabel', 'Nectar'} <= nombres:
        return 'fantasma'
    if propiedades['Efervescencia'] >= 2.5 and fuerza >= 2.6 and len(nombres) >= 2:
        return 'explosion'
    if fuerza >= 4 and len(nombres) >= 2:
        return 'fuego'
    if fuerza >= 3.5 and puntuacion < 43:
        return 'desmayo'
    if puntuacion < 63 or (propiedades['Acidez'] >= 3 and propiedades['Dulzor'] >= 3.5 and puntuacion < 70):
        return 'vomito'
    return 'gusto'


class TestArbolDecision(unittest.TestCase):
    def test_estructura_binaria(self):
        self.assertIsInstance(ARBOL_REACCIONES, ArbolBinarioDecision)
        visitados, hojas = set(), []
        pendientes = [(ARBOL_REACCIONES.raiz, 0)]
        altura = 0
        while pendientes:
            nodo, profundidad = pendientes.pop()
            self.assertIsInstance(nodo, NodoDecision)
            self.assertNotIn(id(nodo), visitados)
            visitados.add(id(nodo))
            altura = max(altura, profundidad)
            if nodo.es_hoja():
                hojas.append(nodo.resultado)
                self.assertIsNone(nodo.izquierda)
                self.assertIsNone(nodo.derecha)
            else:
                self.assertTrue(callable(nodo.condicion))
                pendientes.extend([(nodo.izquierda, profundidad + 1), (nodo.derecha, profundidad + 1)])
        self.assertEqual(len(visitados), 23)
        self.assertEqual(len(hojas), 12)
        self.assertEqual(set(hojas), set(ETIQUETAS))
        self.assertEqual(altura, 11)

    def test_recorrido_y_prioridad(self):
        ruta = []
        self.assertEqual(elegir_reaccion([], None, None, True, ruta), 'explosion')
        self.assertEqual(ruta, [('¿Sobrebatido?', True)])
        ruta = []
        receta = ['Baileys', 'Limones'] + ['TasaHielo'] * 3
        self.assertEqual(elegir_reaccion(receta, calcular_propiedades(receta), 100, recorrido=ruta), 'vomito')
        self.assertEqual([valor for _, valor in ruta], [False, False, True])
        ruta = []
        receta = ['Bacardi', 'CocaCola']
        p = calcular_propiedades(receta)
        self.assertEqual(elegir_reaccion(receta, p, calcular_puntuacion(receta,p), recorrido=ruta), 'gusto')
        self.assertEqual(len(ruta), 11)
        self.assertTrue(all(not valor for _, valor in ruta))

    def test_equivalencia_recetas(self):
        # Todas las multiconjuntos de 0 a 5 ingredientes, incluidos repetidos.
        cantidad = 0
        for n in range(6):
            for receta in combinations_with_replacement(ingredientes, n):
                evaluables = [i for i in receta if i != 'TasaHielo']
                p = calcular_propiedades(evaluables)
                score = calcular_puntuacion(evaluables, p) if evaluables else 0.0
                for sobrebatido in (False, True):
                    self.assertEqual(elegir_reaccion(receta, p, score, sobrebatido),
                                     referencia(receta, p, score, sobrebatido), receta)
                    cantidad += 1
        self.assertEqual(cantidad, 40698)

    def test_umbrales(self):
        receta = ['Ron', 'Baileys']
        for fuerza, frio, gas, acidez, dulce, score in product(
            (2.59, 2.6, 3.49, 3.5, 3.99, 4), (3.59, 3.6), (2.49, 2.5),
            (2.99, 3), (3.49, 3.5), (42.99, 43, 62.99, 63, 69.99, 70, 92.99, 93)):
            p = dict(Fuerza=fuerza, Frialdad=frio, Efervescencia=gas, Acidez=acidez, Dulzor=dulce)
            self.assertEqual(elegir_reaccion(receta,p,score), referencia(receta,p,score))

    def test_controlador_servir_y_sobrebatir(self):
        arbol_ast = ast.parse((Path(__file__).resolve().parents[1] / 'main.py').read_text())
        nodos = [n for n in arbol_ast.body if isinstance(n, ast.FunctionDef) and
                 n.name in ('actualizar_servir','actualizar_batido')]
        llamadas = []
        def selector(*args, **kwargs):
            resultado = elegir_reaccion(*args, **kwargs)
            llamadas.append(resultado)
            return resultado
        sonido = SimpleNamespace(stop=lambda: None, play=lambda **kwargs: None)
        ns = dict(animacion_servir={'inicio':0,'sonido_iniciado':False}, animacion_batido=None,
                  pygame=SimpleNamespace(time=SimpleNamespace(get_ticks=lambda:5000)),
                  DURACION_DESPLAZAMIENTO=500,DURACION_SERVICIO=4000,COCTELERA_X_SERVIR=820,
                  sonido_servir=sonido,sonido_batido=sonido,mezcla=['Bacardi','Ron'],
                  calcular_propiedades=calcular_propiedades,calcular_puntuacion=calcular_puntuacion,
                  elegir_reaccion=selector,ReaccionVisual=lambda tipo,*args:tipo,banco_reacciones=None,
                  estado_batido=estado_batido,fuentes_batido={'teclado'})
        exec(compile(ast.Module(body=nodos,type_ignores=[]),'main.py','exec'),ns)
        ns['actualizar_servir']()
        self.assertEqual(ns['animacion_reaccion'],'fuego')
        ns['animacion_batido'] = 0
        ns['actualizar_batido']()
        self.assertEqual(ns['animacion_reaccion'],'explosion')
        self.assertEqual(llamadas,['fuego','explosion'])

if __name__ == '__main__':
    unittest.main()
