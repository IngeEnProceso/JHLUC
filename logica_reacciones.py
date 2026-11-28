"""Catálogo de reacciones ficticias; no cambia el algoritmo de puntuación."""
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


def elegir_reaccion(mezcla, propiedades, puntuacion, sobrebatido=False):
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
    if puntuacion >= UMBRAL_CELESTIAL:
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


def estado_batido(tiempo_ms, sostenido):
    """Una pulsación breve bate 2 s; mantener la acción permite sobrebatir."""
    if sostenido and tiempo_ms >= SOBREBATIDO_MS:
        return 'explosion'
    if not sostenido and tiempo_ms >= BATIDO_NORMAL_MS:
        return 'listo'
    return 'batiendo'
