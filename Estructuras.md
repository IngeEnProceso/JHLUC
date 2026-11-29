# Arquitectura de Software: Estructuras de Datos del Sistema

El juego **Jonathan Hasta La Última Copa** implementa diferentes estructuras de datos para administrar la música, almacenar los ingredientes de las mezclas, consultar sus propiedades y compatibilidades, navegar por la interfaz y determinar las reacciones de Jonathan.

A continuación, se describe cada estructura, su funcionamiento, la razón de su elección y la complejidad computacional de sus principales operaciones.

## 1. Cola enlazada: Administración de la música

**Caso de uso:** Administración de la lista de reproducción musical del juego (`cola_musica`).

**Funcionamiento:** Se implementó una cola enlazada mediante nodos. Cada nodo almacena una canción y una referencia al siguiente nodo. La estructura mantiene dos referencias principales: `frente`, que apunta al primer elemento, y `final`, que apunta al último.

Cuando termina una canción, el sistema utiliza un evento de Pygame para desencolarla y reproducir la siguiente. Las canciones se reproducen en el mismo orden en que fueron agregadas.

**¿Por qué se utilizó?**

Se eligió una cola porque el comportamiento requerido corresponde al principio FIFO (*First In, First Out*): la primera canción agregada debe ser la primera en reproducirse. Además, al utilizar nodos enlazados, no es necesario desplazar los demás elementos cuando se elimina una canción.

**Complejidad de las operaciones:**

| Operación | Complejidad | Explicación |
|---|---|---|
| `encolar()` | O(1) | Agrega un nodo al final mediante la referencia `final`. |
| `desencolar()` | O(1) | Elimina el primer nodo y actualiza `frente`. |
| `esta_vacia()` | O(1) | Comprueba si `frente` es `None`. |

La cola permite administrar la reproducción musical de manera ordenada y eficiente.

## 2. Grafo no dirigido y ponderado: Compatibilidad entre ingredientes

**Caso de uso:** Almacenamiento y consulta de los valores de compatibilidad entre las diferentes bebidas e ingredientes.

**Funcionamiento:** Se implementó un grafo no dirigido y ponderado mediante listas de adyacencia, utilizando diccionarios de Python.

Cada vértice representa un ingrediente y cada arista representa la relación de compatibilidad entre dos ingredientes. El peso de la arista almacena el valor numérico de dicha compatibilidad.

Por ejemplo, si existe una arista entre los vértices A y B con peso 0.8, significa que su compatibilidad está representada por ese valor. Al ser un grafo no dirigido, la relación es simétrica: la compatibilidad entre A y B es la misma que entre B y A.

**¿Por qué se utilizó?**

Se eligió un grafo porque permite representar relaciones entre múltiples elementos sin necesidad de establecer una estructura secuencial. Además, facilita consultar la compatibilidad entre dos ingredientes y obtener las relaciones de un ingrediente específico.

La representación mediante listas de adyacencia evita almacenar innecesariamente todas las posibles relaciones, especialmente cuando no todos los ingredientes tienen una conexión explícita.

**Complejidad de las operaciones:**

| Operación | Complejidad promedio | Explicación |
|---|---|---|
| `agregar_vertice()` | O(1) | Inserta un vértice en el diccionario si no existe. |
| `agregar_arista()` | O(1) | Registra la relación y su peso en ambos sentidos. |
| `existe_arista()` | O(1) | Consulta si existe una conexión entre dos vértices. |
| `obtener_peso()` | O(1) | Consulta el peso asociado a una arista. |
| `vecinos()` | O(1) | Obtiene el diccionario de vecinos; recorrerlo posteriormente cuesta O(d), donde d es el número de vecinos. |

En términos de almacenamiento, el grafo utiliza O(V + E), donde V representa la cantidad de vértices y E la cantidad de aristas.

## 3. Arreglo dinámico: Ingredientes de la mezcla

**Caso de uso:** Almacenamiento de los ingredientes que el jugador agrega durante una partida (`mezcla`).

**Funcionamiento:** Se utiliza una lista nativa de Python (`list`), que funciona como un arreglo dinámico. Esta estructura almacena los nombres de los ingredientes seleccionados y permite agregar nuevos elementos durante la ejecución.

Cada vez que el jugador agrega un ingrediente, este se incorpora a la lista. Posteriormente, la información almacenada se utiliza para calcular las propiedades de la mezcla, consultar compatibilidades y determinar la reacción correspondiente.

**¿Por qué se utilizó?**

Se eligió una lista porque la cantidad de ingredientes de una mezcla no está definida de antemano. El arreglo dinámico permite aumentar o reducir su tamaño según sea necesario, sin tener que implementar manualmente la administración de memoria.

También permite conservar el orden en el que se agregaron los ingredientes y admite elementos repetidos, algo necesario para el funcionamiento del juego.

**Complejidad de las operaciones:**

| Operación | Complejidad | Explicación |
|---|---|---|
| `append()` | O(1) amortizado | Agrega un elemento al final. En ocasiones puede requerir redimensionamiento, lo que cuesta O(n). |
| Acceso por índice | O(1) | Permite consultar directamente un elemento. |
| Recorrido | O(n) | Recorre todos los ingredientes almacenados. |
| `count()` | O(n) | Cuenta cuántas veces aparece un ingrediente. |
| Búsqueda por valor | O(n) | Comprueba si un ingrediente está presente. |

Se trata de una estructura apropiada porque facilita la manipulación de una colección cuyo tamaño cambia constantemente durante la partida.

## 4. Lista doblemente enlazada circular: Navegación por los ingredientes

**Caso de uso:** Administración del carrusel de bebidas e ingredientes de la cantina (`cola_bebidas`).

**Funcionamiento:** Aunque inicialmente se denominó `ColaCircular`, su implementación corresponde realmente a una lista doblemente enlazada circular.

Está compuesta por nodos que almacenan un dato y dos referencias: `siguiente` y `anterior`. Cada nodo apunta al siguiente y al anterior, formando una estructura circular en la que el último elemento está conectado con el primero.

La estructura mantiene las referencias `frente` y `final`. El jugador puede desplazarse hacia adelante o hacia atrás modificando la referencia `frente`, que representa el ingrediente seleccionado actualmente.

**¿Por qué se utilizó?**

Se eligió esta estructura porque la navegación debe ser cíclica y bidireccional. El jugador puede recorrer los ingredientes en ambos sentidos y, al llegar a cualquiera de los extremos, continuar desde el extremo contrario sin encontrar límites.

Además, no es necesario desplazar elementos ni modificar sus posiciones para cambiar el ingrediente seleccionado: basta con actualizar una referencia.

**Complejidad de las operaciones:**

| Operación | Complejidad | Explicación |
|---|---|---|
| `encolar()` | O(1) | Inserta un nuevo nodo al final y actualiza los enlaces. |
| `siguiente()` | O(1) | Avanza la referencia `frente` al siguiente nodo. |
| `anterior()` | O(1) | Retrocede la referencia `frente` al nodo anterior. |
| `obtener_actual()` | O(1) | Devuelve el dato del nodo seleccionado. |
| `esta_vacia()` | O(1) | Comprueba si existe un nodo inicial. |

Esta estructura permite una navegación fluida por el catálogo sin necesidad de realizar búsquedas o desplazamientos dentro de un arreglo.

## 5. Diccionarios: Almacenamiento de propiedades de los ingredientes

**Caso de uso:** Almacenamiento de las características individuales de cada ingrediente en los archivos de datos del juego.

**Funcionamiento:** Se utilizan diccionarios nativos de Python para asociar el nombre de cada ingrediente con otro diccionario que contiene sus propiedades y respectivos valores numéricos.

Entre las propiedades almacenadas se encuentran:

- **Fuerza:** intensidad asociada al ingrediente.
- **Dulzor:** nivel de dulzura.
- **Acidez:** nivel de acidez.
- **Efervescencia:** capacidad de producir burbujas.
- **Frialdad:** nivel de frío.
- **Sabor:** intensidad de su característica de sabor.

De esta manera, cada ingrediente cuenta con sus propios valores, que posteriormente se consultan para calcular las propiedades generales de la mezcla.

**¿Por qué se utilizaron?**

Se eligieron los diccionarios porque permiten asociar información mediante claves descriptivas, haciendo que los datos sean fáciles de consultar y modificar.

En lugar de utilizar posiciones numéricas para identificar cada propiedad, se pueden consultar directamente mediante nombres como `"Acidez"` o `"Fuerza"`. Esto mejora la legibilidad del código y facilita agregar nuevas propiedades o modificar los valores existentes.

**Complejidad de las operaciones:**

| Operación | Complejidad promedio | Explicación |
|---|---|---|
| Consulta por clave | O(1) | Accede directamente al valor asociado a una clave. |
| Inserción | O(1) | Agrega una nueva asociación entre clave y valor. |
| Modificación | O(1) | Actualiza el valor asociado a una clave existente. |
| Eliminación | O(1) | Elimina una asociación mediante su clave. |
| Recorrido | O(n) | Recorre las asociaciones almacenadas. |

Estas complejidades son promedios, ya que los diccionarios utilizan tablas hash y algunas operaciones pueden presentar un costo mayor en situaciones excepcionales.

## 6. Árbol binario de decisión: Reacciones de Jonathan

**Caso de uso:** Determinación de la animación o reacción que se ejecutará después de evaluar una mezcla.

**Funcionamiento:** Se implementó un árbol binario de decisión mediante dos clases: `NodoDecision` y `ArbolBinarioDecision`.

Cada nodo interno contiene una condición que se evalúa durante la ejecución y dos referencias a sus hijos: izquierda y derecha. La rama izquierda representa el cumplimiento de la condición, mientras que la derecha representa su incumplimiento.

El recorrido comienza en la raíz y continúa por una sola rama en cada decisión, hasta llegar a una hoja. Las hojas contienen los resultados posibles, que representan las reacciones o animaciones de Jonathan.

El árbol permite organizar las condiciones de evaluación de acuerdo con un orden de prioridad. Por lo tanto, la primera condición que se cumple determina el resultado.

**¿Por qué se utilizó?**

Se eligió un árbol binario porque permite organizar múltiples condiciones de manera jerárquica, separando la evaluación de las reglas de la ejecución de las animaciones.

Además, facilita modificar, agregar o reorganizar condiciones sin tener que construir una extensa secuencia de instrucciones condicionales dentro de la lógica principal del juego.

**Complejidad de las operaciones:**

| Operación | Complejidad | Explicación |
|---|---|---|
| Crear un nodo | O(1) | Inicializa sus atributos y referencias. |
| Evaluar el árbol | O(h) | Recorre una rama desde la raíz hasta una hoja, donde h es la altura del árbol. |
| Construir el árbol | O(n) | Crea los nodos correspondientes a las condiciones y resultados. |

En el mejor caso, si el resultado se encuentra en la primera decisión, el recorrido es O(1). En el peor caso es O(h), que puede llegar a O(n) si el árbol está completamente desequilibrado.

En esta implementación, las condiciones se organizan principalmente como una cadena de decisiones por prioridad, por lo que no se debe asumir que el recorrido es necesariamente O(log n).

---

## Conclusión

Las estructuras de datos seleccionadas responden a necesidades específicas del funcionamiento del juego. La cola permite organizar la reproducción musical; el grafo representa las relaciones de compatibilidad; el arreglo dinámico almacena los ingredientes de cada mezcla; la lista doblemente enlazada circular permite navegar por la cantina; los diccionarios organizan las propiedades de los ingredientes; y el árbol binario de decisión determina las reacciones de Jonathan.

La combinación de estas estructuras permite distribuir las responsabilidades del sistema, mantener organizada la información y realizar las operaciones necesarias de manera eficiente.
