# Árbol binario de decisión — Reacciones de Jonathan

## Propósito

Seleccionar una de las nueve animaciones existentes a partir de los ingredientes, las propiedades de la mezcla, la puntuación y el sobrebatido. No se modifican las reglas, los sprites, los tiempos, la fórmula de puntuación ni el motor visual.

## Implementación

- `structures.py`: `NodoDecision` almacena nombre, condición, hijo izquierdo, hijo derecho y resultado. Las hojas no tienen hijos; los nodos internos tienen exactamente dos. `ArbolBinarioDecision.evaluar()` comienza en la raíz y recorre una única rama hasta una hoja.
- `logica_reacciones.py`: `construir_arbol_reacciones()` crea el árbol de abajo hacia arriba una sola vez. `elegir_reaccion()` prepara el contexto y consulta `ARBOL_REACCIONES`.
- `main.py`: `actualizar_servir()` consulta el árbol al terminar de beber; `actualizar_batido()` también lo consulta al superar los cinco segundos de batido sostenido. El identificador devuelto se pasa al motor `ReaccionVisual` sin alterar su funcionamiento.

## Representación del árbol completo

Cada condición tiene dos hijos: la rama izquierda (sí) termina en una hoja y la rama derecha (no) continúa al siguiente nodo. La última rama derecha también es una hoja. Esta forma asimétrica conserva exactamente las prioridades del código original, incluso cuando varias condiciones son verdaderas simultáneamente.

| Nodo, en orden desde la raíz | Izquierda (sí) | Derecha (no) |
|---|---|---|
| 1. Sobrebatido | Explosión | Nodo 2 |
| 2. Sin ingredientes distintos del hielo | Congelado | Nodo 3 |
| 3. Baileys y limón | Vómito | Nodo 4 |
| 4. Al menos 3 hielos o frialdad ≥ 3,6 | Congelado | Nodo 5 |
| 5. Puntuación ≥ 93 | Celestial | Nodo 6 |
| 6. Four Loko y Smirnoff Tamarindo | Rayo | Nodo 7 |
| 7. Cachaza, Buchanan's, Blue Label y Néctar | Fantasma | Nodo 8 |
| 8. Efervescencia ≥ 2,5, fuerza ≥ 2,6 y al menos 2 ingredientes distintos (sin hielo) | Explosión | Nodo 9 |
| 9. Fuerza ≥ 4 y al menos 2 ingredientes distintos (sin hielo) | Fuego | Nodo 10 |
| 10. Fuerza ≥ 3,5 y puntuación < 43 | Desmayo | Nodo 11 |
| 11. Puntuación < 63 o acidez ≥ 3, dulzor ≥ 3,5 y puntuación < 70 | Vómito | Gusto |

El árbol tiene 11 nodos internos y 12 hojas (23 nodos en total), con 9 resultados distintos. Explosión, congelamiento y vómito aparecen en dos hojas cada uno. La altura es 11 aristas. No es un ABB ni un AVL: no almacena claves ordenadas ni necesita balanceo.

## Complejidad

Sea n la cantidad de ingredientes añadidos y h la altura del árbol. Construir el contexto mediante un conjunto y contar los hielos cuesta O(n) en tiempo esperado y O(n) de espacio en el peor caso. Recorrer el árbol cuesta O(h) en tiempo (las consultas de conjuntos son O(1) esperado para las condiciones de tamaño fijo) y O(1) de espacio auxiliar sin traza. La selección completa cuesta O(n+h) en tiempo esperado. El árbol ya construido ocupa O(r) espacio para r nodos de decisión; se construye en O(r) tiempo. En esta versión h=11, por lo que se realizan como máximo 11 evaluaciones de condiciones. La fórmula de puntuación original se ejecuta antes y su comparación de parejas conserva su costo O(n²), independientemente del árbol.

## Prueba para sustentación

Desde la carpeta JHLUC, ejecutar `python -m unittest discover -s tests -v`.

Para observar el recorrido sin abrir Pygame, ejecutar `python demo_arbol.py`. La demostración evalúa las nueve recetas y muestra las condiciones visitadas. El recorrido es opcional; no altera los resultados del juego.

## Validación

Las pruebas comprueban el árbol (23 nodos, 12 hojas, nueve resultados), el recorrido y prioridades, 40.698 evaluaciones de recetas de hasta cinco ingredientes (con y sin sobrebatido), 768 escenarios en los umbrales de decisión y la integración con las dos funciones del controlador. También se conservan las pruebas anteriores. La validación es de código y lógica; no se ha ejecutado la ventana gráfica ni el audio en el entorno de entrega.

## Integración sobre JHLUC(2).zip

El grafo existente (`Grafo` en `structures.py`, `grafo_compatibilidad` en `data/compatibilidad.py`) se conserva sin modificaciones. El cálculo de compatibilidad sigue consultando sus aristas ponderadas. El árbol es independiente y recibe el resultado de ese cálculo junto con las propiedades y los ingredientes. No se modifican `game.py`, los datos, las animaciones ni los activos.

El ZIP fuente contiene tres pistas MP3 adicionales con nombres mal codificados que no aparecen en `rhythm.json`. La prueba de ritmo ya fallaba antes de esta integración; se conservan los recursos originales y la prueba para no modificar el sistema musical.
