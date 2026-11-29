# Manual de Usuario: Jonathan Hasta La Última Copa

Bienvenido a **Jonathan Hasta La Última Copa**, un simulador arcade interactivo de coctelería desarrollado en Python utilizando la librería Pygame. Toma el control de la barra y prepara las combinaciones más sorprendentes para Jonathan.

## Interfaz y Controles del Juego

El juego cuenta con un panel inferior interactivo compuesto por tres botones principales, el botón de “Echar”, con el que también se puede interactuar usando Z, este va a añadir el ingrediente seleccionado a la coctelera, el botón de “Batir”, con el que también se puede interactuar usando X, este va a empezar la animación de batir y no podrán echarse más ingredientes, por último “Servir”, que también puede hacerse con C, esto lleva la bebida servida a Jonathan y activa la animación del momento, al presionar cualquiera hay una retroalimentación visual donde se ve claramente que botón está presionado.

## Instrucciones Paso a Paso para el Servicio

### Paso 1: Selección e Inclusión de Ingredientes
* Revisa la bebida activa que resalta sobre las demás y elige la que consideras deberías echar.
* Presiona **Echar**. La botella correspondiente se acercará y se servirá en la coctelera.
* **Objetos Especiales:** Si agregas **Limones** o **Hielo**, se depositarán dentro del coctel y modificarán su temperatura y sabor.
### Paso 2: El Arte del Batido
* Mantén presionado o pulsa el botón **Batir**. La coctelera pasará instantáneamente a un estado cerrado, escucharás cómo se bate el contenido, esta fase es breve, intenta no batir demasiado.
### Paso 3: Servir y Evaluar
* Cuando la mezcla esté lista, pulsa **Servir**. 
* La coctelera abierta se deslizará y se servirá
* La copa de servicio ascenderá y Jonathan va a tomar, aquí verás la reacción de Jonathan, una de las animaciones; puede congelarse, levitar o quizá to

---

## 🎵 Ambiente y Audio
* El bar está equipado con un parlante (**Bafle**) lateral animado. Mientras la música suena, el bafle se expandirá armónicamente e irradiará ondas sonoras usando curvas de opacidad según los pulsos del ritmo musical procesados desde el archivo `rhythm.json`.
* Las luces del bar (`LucesBar`) reaccionan de forma aditiva y dinámica en perfecta sincronía con la pista de audio actual.



