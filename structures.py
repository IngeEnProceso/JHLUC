class NodoCola:

    def __init__(self, dato):
        self.dato = dato
        self.siguiente = None


class Cola:

    def __init__(self):
        self.frente = None
        self.final = None

    def encolar(self, dato):

        nuevo = NodoCola(dato)

        if self.esta_vacia():
            self.frente = nuevo
            self.final = nuevo

        else:
            self.final.siguiente = nuevo
            self.final = nuevo

    def desencolar(self):

        if self.esta_vacia():
            return None

        dato = self.frente.dato

        self.frente = self.frente.siguiente

        if self.frente is None:
            self.final = None

        return dato

    def esta_vacia(self):
        return self.frente is None

class NodoCircular:

    def __init__(self, dato):
        self.dato = dato
        self.siguiente = None
        self.anterior = None

# en realidad no es una ColaCircular, es una lista doblemente enlazada circular
class ColaCircular:

    def __init__(self):
        self.frente = None
        self.final = None

    def encolar(self, dato):

        nuevo = NodoCircular(dato)

        if self.frente is None:
            self.frente = nuevo
            self.final = nuevo

            nuevo.siguiente = nuevo
            nuevo.anterior = nuevo

        else:
            nuevo.anterior = self.final
            nuevo.siguiente = self.frente

            self.final.siguiente = nuevo
            self.frente.anterior = nuevo

            self.final = nuevo

    def siguiente(self):

        if self.frente is not None:
            self.frente = self.frente.siguiente

    def anterior(self):

        if self.frente is not None:
            self.frente = self.frente.anterior

    def obtener_actual(self):

        if self.frente is None:
            return None

        return self.frente.dato

    def esta_vacia(self):
        return self.frente is None

class Grafo:
    """Grafo no dirigido y ponderado (lista de adyacencia). Permite bucles."""

    def __init__(self):
        self.adyacencia = {}  # {vertice: {vecino: peso}}

    def agregar_vertice(self, vertice):
        if vertice not in self.adyacencia:
            self.adyacencia[vertice] = {}

    def agregar_arista(self, a, b, peso):
        self.agregar_vertice(a)
        self.agregar_vertice(b)
        self.adyacencia[a][b] = peso
        self.adyacencia[b][a] = peso  # no dirigido (si a == b, es el mismo bucle)

    def existe_arista(self, a, b):
        return a in self.adyacencia and b in self.adyacencia[a]

    def obtener_peso(self, a, b):
        if not self.existe_arista(a, b):
            return None
        return self.adyacencia[a][b]

    def vecinos(self, vertice):
        return self.adyacencia.get(vertice, {})

    def vertices(self):
        return list(self.adyacencia.keys())

    @staticmethod
    def desde_matriz(matriz):
        """Construye el grafo a partir de un diccionario de diccionarios."""
        grafo = Grafo()
        for a, fila in matriz.items():
            grafo.agregar_vertice(a)
            for b, peso in fila.items():
                if grafo.existe_arista(a, b) and grafo.obtener_peso(a, b) != peso:
                    raise ValueError(f"Compatibilidad asimétrica: {a}-{b}")
                grafo.agregar_arista(a, b, peso)
        return grafo