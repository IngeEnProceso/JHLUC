"""Árbol binario de decisión para las nueve reacciones del juego."""
from structures import NodoDecision, ArbolBinarioDecision
ETIQUETAS = {
    'rayo': '¡ELECTROCUTADO!', 'fantasma': '¡SE LE SALIÓ EL ALMA!',
    'explosion': '¡MEZCLA EXPLOSIVA!', 'fuego': '¡ESCUPIÓ FUEGO!',
    'congelado': '¡SE CONGELÓ!', 'vomito': '¡NO LO AGUANTÓ!',
    'desmayo': '¡FUERA DE COMBATE!', 'gusto': '¡DELICIOSO!',
    'celestial': '¡ÉXTASIS CELESTIAL!',
}
BATIDO_NORMAL_MS = 2000
SOBREBATIDO_MS = 5000
UMBRAL_CELESTIAL = 93.0  # excelencia alcanzable con el modelo original


def construir_arbol_reacciones():
    """Conserva el orden de prioridad original. Sí -> izquierda, no -> derecha.

    Se construye de abajo hacia arriba, una sola vez, al importar el módulo.
    Cada regla es un nodo interno; cada resultado, una hoja independiente.
    """
    reglas = (
        ("¿Sobrebatido?", lambda c: c['sobrebatido'], 'explosion'),
        ("¿Sin ingredientes distintos del hielo?", lambda c: not c['nombres'], 'congelado'),
        ("¿Baileys y limón?", lambda c: {'Baileys', 'Limones'} <= c['nombres'], 'vomito'),
        ("¿Tres hielos o frialdad >= 3.6?",
         lambda c: c['hielos'] >= 3 or c['propiedades']['Frialdad'] >= 3.6, 'congelado'),
        ("¿Puntuación >= 93?", lambda c: c['puntuacion'] >= UMBRAL_CELESTIAL, 'celestial'),
        ("¿Four Loko y Smirnoff Tamarindo?",
         lambda c: {'FourLoko', 'SmirnoffTamarindo'} <= c['nombres'], 'rayo'),
        ("¿Cachaza, Buchanan's, Blue Label y Néctar?",
         lambda c: {'Cachaza', 'buchana', 'BlueLabel', 'Nectar'} <= c['nombres'], 'fantasma'),
        ("¿Mezcla volátil?", lambda c: c['propiedades']['Efervescencia'] >= 2.5
         and c['fuerza'] >= 2.6 and len(c['nombres']) >= 2, 'explosion'),
        ("¿Fuerza >= 4 y dos ingredientes distintos?",
         lambda c: c['fuerza'] >= 4 and len(c['nombres']) >= 2, 'fuego'),
        ("¿Fuerza >= 3.5 y puntuación < 43?",
         lambda c: c['fuerza'] >= 3.5 and c['puntuacion'] < 43, 'desmayo'),
        ("¿Puntuación baja o mezcla ácida y dulce?",
         lambda c: c['puntuacion'] < 63 or (c['propiedades']['Acidez'] >= 3
         and c['propiedades']['Dulzor'] >= 3.5 and c['puntuacion'] < 70), 'vomito'),
    )
    nodo = NodoDecision.hoja('gusto')
    for nombre, condicion, resultado in reversed(reglas):
        nodo = NodoDecision(nombre, condicion,
                            izquierda=NodoDecision.hoja(resultado), derecha=nodo)
    return ArbolBinarioDecision(nodo)


ARBOL_REACCIONES = construir_arbol_reacciones()


def elegir_reaccion(mezcla, propiedades, puntuacion, sobrebatido=False, recorrido=None):
    """Prepara el contexto y devuelve la hoja alcanzada por el árbol.

    Si se proporciona una lista en recorrido, registra las decisiones visitadas
    para depuración o sustentación, sin modificar la animación.
    """
    contexto = {'sobrebatido': sobrebatido}
    if not sobrebatido:
        contexto.update(nombres=set(mezcla) - {'TasaHielo'},
                        fuerza=propiedades['Fuerza'],
                        hielos=mezcla.count('TasaHielo'),
                        propiedades=propiedades, puntuacion=puntuacion)
    return ARBOL_REACCIONES.evaluar(contexto, recorrido)


def estado_batido(tiempo_ms, sostenido):
    """Una pulsación breve bate 2 s; mantener la acción permite sobrebatir."""
    if sostenido and tiempo_ms >= SOBREBATIDO_MS:
        return 'explosion'
    if not sostenido and tiempo_ms >= BATIDO_NORMAL_MS:
        return 'listo'
    return 'batiendo'
