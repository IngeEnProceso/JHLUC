"""Calibración visual: todas las coordenadas de escena usan el lienzo 1000x563."""
from pathlib import Path
import sys
BASE_DIR = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
ASSETS_DIR = BASE_DIR / 'assets'
SPRITES_MANIFEST = ASSETS_DIR / 'sprites.json'
DESTROYED_BAR = ASSETS_DIR / 'bar_destruido.png'
CHARACTER_SCALE = 0.48  # escala respecto al JPG original de cuerpo completo
CHARACTER_X = 835      # centro de cintura, no centro del recorte
CHARACTER_Y = 382      # cintura alineada con borde del mostrador
BAR_Y = 382
UI_Y = 448
MOUTH_OFFSET_X = 0     # corrección adicional en píxeles de pantalla para boca del fuego
MOUTH_OFFSET_Y = 0
FLIGHT_SCALE = 0.60    # perspectiva gradual durante el vuelo; cuerpo y zapatos visibles
FIRE_SHIFT_X = -100    # espacio para la llama incluida en el PNG
SMOOTH_SPRITES = False # False = nearest-neighbor, aspecto pixelado
DESTROYED_TOP_SOURCE_Y = 535 # borde superior del mostrador en JPG destruido
DESTROYED_UI_SOURCE_Y = 625  # borde inferior de la parte visible de madera
