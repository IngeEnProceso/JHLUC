# Arquitectura de Software: Estructuras de Datos del Sistema

Este documento detalla la implementación y justificación técnica de las estructuras de datos utilizadas en el juego "Jonathan Hasta La Última Copa" para resolver problemas de concurrencia, animaciones por fases y control de inventarios físicos.

## 1. Listas Enlazadas y Estructuras Lineales Clásicas

### `Cola`
* **Caso de Uso:** Administración de la lista de reproducción musical (`cola_musica`).
* **Justificación:** Sigue rigurosamente el principio **FIFO** (*First In, First Out*). El sistema detecta mediante un evento nativo de Pygame (`MUSIC_END`) cuándo finaliza la pista actual para desencadenar el descolado de la siguiente canción en la fila, garantizando una transición musical fluida y ordenada.

### `ColaCircular` (Circular Queue / Ring Buffer)
* **Caso de Uso:** Carrusel dinámico de selección de bebidas de la barra (`cola_bebidas`).
* **Justificación:** Permite al jugador navegar cíclicamente por todo el catálogo disponible de botellas e ingredientes sin interrupciones ni desbordamientos de límites. Al llegar al último ingrediente, el puntero del "siguiente" se enlaza directamente de regreso al primero, permitiendo una exploración infinita en la interfaz.

---

## 2. Estructuras No Lineales y Colecciones Complejas

### `Grafo` (Graph)
* **Caso de Uso:** Mapeo de compatibilidad de sustancias y preparación del juego en Python de fondo [de nuestras conversaciones pasadas].
* **Justificación:** Los ingredientes y líquidos actúan como **vértices** (nodos), mientras que las interacciones químicas válidas, mezclas permitidas o reacciones colaterales se modelan a través de **aristas** (conexiones) [de nuestras conversaciones pasadas]. Esto facilita la verificación en tiempo de ejecución de si la combinación de licores seleccionada es compatible o si generará un trago explosivo/inbebible [de nuestras conversaciones pasadas].

### `Diccionario` / Matriz Asociativa (Hash Map)
* **Caso de Uso:** Indexación inmediata de rectángulos de colisión para la UI (`botones`) y mapeo de catálogos (`bottle_indices`).
* **Justificación:** Permite asociar una clave única de tipo cadena (ej. `"SmirnoffTamarindo"` o `"batir"`) directamente con sus coordenadas rectangulares de interacción en pantalla o su índice numérico dentro del arreglo de imágenes. Esto garantiza búsquedas rápidas en tiempo constante `O(1)` cada vez que ocurre un evento de clic del ratón.

---

## 3. Estructuras de Datos Temporales y de Estado

### `Set` / Conjunto Mutante (`fuentes_batido`)
* **Caso de Uso:** Registro concurrente de dispositivos de entrada activos para la acción de agitar.
* **Justificación:** Almacena de forma única qué periféricos específicos (por ejemplo, el teclado y el ratón en simultáneo) están enviando la orden de batido. Al ser un conjunto de elementos únicos, evita la redundancia: si el jugador libera un dispositivo pero mantiene presionado el otro, la estructura no cancela la animación ni el sonido hasta que el conjunto se vacíe por completo, previniendo comportamientos erráticos en el control.

### `Lista Estática / Arreglo` (`bottle_data`)
* **Caso de Uso:** Almacenamiento posicional indexado de los recursos gráficos en los estantes.
* **Justificación:** Estructura secuencial contigua que guarda tuplas fijas de datos de configuración por botella: `(Nombre, X, Y, Ancho, Alto)`. Es ideal para realizar iteraciones limpias al momento de instanciar y escalar por medio de software las texturas del bar al iniciar la aplicación.

