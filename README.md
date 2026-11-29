# Jonathan Hasta La Última Copa — sprites personalizados

Juego local de escritorio Python/Pygame-CE. Esta versión integra los cinco recursos entregados, sin generar anatomía con figuras geométricas. Conserva las reglas de ingredientes, colas, puntuación, tiempos de vertido, batido, servicio, sonidos y los tres botones.

## Iniciar en Windows

Extraer **todo** el ZIP, abrir una terminal en la carpeta `JHLUC` (donde está `main.py`) y ejecutar:

```powershell
python -m pip install -r requirements.txt
python main.py
```

No es una aplicación web: no necesita Canvas/CSS ni servidor. La ventana admite redimensionamiento con escalado lógico de 1000×563 si SDL lo soporta. La versión móvil nativa no está incluida.

## Controles

| Tecla | Acción |
|---|---|
| ← / → | Seleccionar ingredientes |
| Z | ECHAR |
| X | BATIR (toque breve: 2 s de batido normal; mantener 5 s: explosión directa) |
| C | SERVIR después de batir |
| Espacio | Pausar/reanudar solo la música y sus brillos rítmicos; el fondo normal permanece encendido |
| ESC | Reiniciar después de acabar la reacción (incluye restauración del bar, botellas y coctelera) |

Los botones del ratón utilizan el mismo controlador que el teclado. Durante el turno terminado se conserva el desenlace hasta ESC. El rayo y la explosión contienen destellos; evitar estos efectos si se tiene sensibilidad a luces intermitentes.

## Recetas exactas

Echar una vez cada ingrediente, salvo el hielo, y pulsar X y C (esperar que acabe cada acción).

| Reacción | Receta |
|---|---|
| Rayo | Four Loko + Smirnoff Tamarindo |
| Fantasma | Cachaza + Buchanan's + Blue Label + Néctar |
| Explosión | Poker + Cachaza; mantener X durante 5 s, sin C. Alternativa: Poker + Cachaza + Four Loko, batido normal y C |
| Fuego | Bacardi + Ron |
| Hielo | Coca-Cola + 3 hielos |
| Vómito | Baileys + Limón |
| Desmayo | Cachaza + Baileys |
| Like | Bacardi + Coca-Cola |
| Celestial | Bacardi + Ron + Coca-Cola + Limón |

## Calibración rápida

Editar `config_visual.py`. `CHARACTER_SCALE` ajusta uniformemente todos los PNG; `CHARACTER_X`/`CHARACTER_Y` son el punto de cintura; `MOUTH_OFFSET_X`/`MOUTH_OFFSET_Y` corrigen el origen de las partículas del fuego en píxeles del lienzo. `FLIGHT_SCALE` controla la perspectiva gradual de los vuelos y `FIRE_SHIFT_X` el desplazamiento lateral de la llamarada. `BAR_Y` y `UI_Y` controlan la oclusión. Cada PNG tiene además un ancla y una boca local en `assets/sprites.json`. Ver `ACTIVOS.md` para más información.

## Comprobación

```powershell
python -m unittest discover -s tests -v
```

Las pruebas de transparencia requieren Pillow, NumPy y SciPy, opcionales para regenerar los PNG. Las demás se ejecutan sin estas dependencias. En el entorno de entrega se pasaron 11 pruebas de lógica, archivos, transparencia y temporización; no se pudo ejecutar la ventana SDL ni escuchar el audio porque no había Pygame disponible. `preview_composicion.png` es una vista estática de la composición de recursos, no una captura de ejecución.


## Asset adicional integrado

- `jonathan_vomito_sheet.png`: hoja de 4 cuadros (náusea, chorro, impacto, exhausto) usada para reemplazar la reacción de vómito anterior.

## Árbol binario y grafo de compatibilidad

Esta versión conserva el grafo no dirigido y ponderado de compatibilidad del proyecto. `game.py` lo consulta para calcular la puntuación; `logica_reacciones.py` usa un árbol binario de decisión para escoger la animación, tanto después de beber como al sobrebatir. No se alteraron las reglas ni el motor visual.

```bash
python demo_arbol.py
python -m unittest discover -s tests -v
```

Consulta [ARBOL_BINARIO.md](ARBOL_BINARIO.md) para ver la estructura y las complejidades.
