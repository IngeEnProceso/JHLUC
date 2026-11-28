# Documento de activos — Jonathan Hasta La Última Copa

## Fuente y procesamiento

Los cinco archivos recibidos eran JPG. Se conservan como `assets/sources/*.jpg` con nombres descriptivos. `tools/prepare_sprites.py` recorta la cuadrícula en cuatro cuadrantes y aplica una máscara de fondo casi blanco (mínimo RGB 237 y diferencia entre canales ≤19), conectada a los bordes por cuatro vecinos. Los píxeles blancos encerrados por el arte no se borran. La compresión JPEG puede dejar un pequeño borde residual, pues se evita eliminar a ciegas los brillos. Los PNG se recortan a su caja alfa y se registra el desplazamiento del ancla.

## Inventario de PNG en `assets/`

| Archivo | Uso |
|---|---|
| `jonathan_cuerpo.png` | Base de cuerpo completo, respiración, desmayo y fantasma |
| `jonathan_like.png` | Sonrisa y pulgar arriba originales |
| `jonathan_tiznado.png` | Desenlace de explosión |
| `jonathan_celestial.png` | Cuadrante superior izquierdo: aureola y alas ya dibujadas |
| `jonathan_fuego.png` | Cuadrante superior derecho: cuerpo inclinado y llamarada incluida |
| `jonathan_hielo.png` | Cuadrante inferior izquierdo: bloque de hielo |
| `jonathan_rayo.png` | Cuadrante inferior derecho: esqueleto y chispas |
| `bar_destruido.png` | Fondo completo destruido, sin UI |
| `sprites.json` | Dimensiones, coordenadas de cintura y boca, factor individual de escala, recorte de origen |

Los sprites antiguos no se usan durante el juego normal; el original neutral se conserva como recurso de respaldo si falta el nuevo. Se retiraron los atlas de reacciones generados y su generador anatómico. Ningún ojo, mano, brazo, pierna, zapato o ala se construye mediante geometría en la nueva implementación. Se dibujan solo efectos no anatómicos, como humo, chispas y rayos.

## Ancla y capas

La cintura de cada PNG se registra manualmente respecto a la foto original de referencia, no respecto a su ancho completo (particularmente importante en fuego y celestial). El factor normaliza la distancia cabeza-cintura y la escala general se aplica en `config_visual.py`. El punto de cintura de la escena es `(835,382)`. En vuelo se usa una reducción de perspectiva continua hasta 60% para que el personaje completo quepa en la zona superior; no es un salto de tamaño entre sprites. Durante el fuego se desplaza horizontalmente de forma progresiva para que la llamarada incluida no quede fuera de la ventana.

Orden: fondo y estantes → personaje completo → mostrador y utilería → partículas/HUD. El mostrador comienza en y=382 y conserva el arte original. La imagen destruida se ajusta al mismo corte, y se conserva la UI original desde y=448. Al explotar no se dibujan las botellas interactivas normales. Las botellas que ya están pintadas dentro del fondo destruido siguen visibles porque forman parte de la imagen suministrada; no son objetos interactivos. ESC elimina el estado de explosión y devuelve el escenario normal.

## Animaciones y faltantes

No se suministraron cuatro imágenes independientes de congelación, tres poses de caída, ni un PNG específico de vómito. Para no inventar anatomía, hielo revela progresivamente el único PNG en cuatro etapas, caída rota y desplaza el PNG neutral detrás de la barra, y vómito usa el mismo PNG con tinte, inclinación y partículas líquidas. Fantasma es una copia desaturada/cian de la base a 65% de opacidad, que asciende sobre su cuerpo físico. Durante el servicio se mueve la copa original hacia la boca sin dibujar una mano artificial. Los efectos procedurales son independientes de la anatomía. Las poses son las suministradas, no hojas de animación nuevas dibujadas a mano.

## Conexiones

- `config_visual.py`: rutas y calibración global.
- `reacciones.py`: precarga, fallback, transformaciones de los PNG, partículas, flashes y tiempos.
- `main.py`: controlador, render por capas, fondo destruido, servicio, teclado, luces y reinicio.
- `iluminacion.py`: reloj musical y brillos aditivos; la luz ambiental normal es el fondo original.
- `logica_reacciones.py`, `game.py`, `structures.py`, `data/`: reglas y estructuras conservadas.

## Regenerar los recursos (opcional)

No es necesario instalar estas dependencias ni ejecutar este paso para jugar. Solo si se sustituyen las fuentes:

```powershell
python -m pip install pillow numpy scipy
python tools/prepare_sprites.py
```

Se pueden revisar los siete PNG y sus anclas en `assets/sprites.json`. Para una nueva fotografía, modificar sus coordenadas fuente en `tools/prepare_sprites.py` antes de regenerar. La vista de composición estática usa el PNG de fondo y los sprites reales, no simula los efectos temporales.

## 6. Asset nuevo: vómito

Se añadió `assets/sources/jonathan_vomito_sheet.png` con la versión final aislada de Jonathan y sus efectos. Aunque el resumen del usuario lo describe como una tira 4x1, el archivo entregado corresponde a una hoja aislada 2x2, y se procesa por cuadrantes funcionales: náusea, chorro, impacto y exhausto. De él se generan cuatro PNG transparentes (`jonathan_vomito_1.png` a `jonathan_vomito_4.png`) usando flood-fill desde el borde para preservar dientes, ojos y brillos internos.
