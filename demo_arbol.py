"""Demostración de la estructura de datos sin abrir la ventana del juego."""
from game import calcular_propiedades, calcular_puntuacion
from logica_reacciones import elegir_reaccion, ETIQUETAS

RECETAS = (
    (['FourLoko', 'SmirnoffTamarindo'], False),
    (['Cachaza', 'buchana', 'BlueLabel', 'Nectar'], False),
    (['Poker', 'Cachaza'], True),
    (['Bacardi', 'Ron'], False),
    (['CocaCola'] + ['TasaHielo'] * 3, False),
    (['Baileys', 'Limones'], False),
    (['Cachaza', 'Baileys'], False),
    (['Bacardi', 'CocaCola'], False),
    (['Bacardi', 'Ron', 'CocaCola', 'Limones'], False),
)

if __name__ == '__main__':
    for mezcla, sobrebatido in RECETAS:
        ingredientes = [i for i in mezcla if i != 'TasaHielo']
        propiedades = calcular_propiedades(ingredientes)
        puntuacion = calcular_puntuacion(ingredientes, propiedades) if ingredientes else 0
        recorrido = []
        resultado = elegir_reaccion(mezcla, propiedades, puntuacion, sobrebatido, recorrido)
        print('\nMezcla:', ' + '.join(mezcla), '| Sobrebatido:', sobrebatido)
        for nombre, cumple in recorrido:
            print(' ', nombre, '->', 'Sí (izquierda)' if cumple else 'No (derecha)')
        print(' Hoja:', resultado, ETIQUETAS[resultado])
