import pygame
import sys
from pathlib import Path
import math
from structures import Cola, ColaCircular
from data.ingredientes import ingredientes
from game import calcular_propiedades, calcular_puntuacion
from reacciones import ReaccionVisual, BancoReacciones
from config_visual import (ASSETS_DIR, SPRITES_MANIFEST, DESTROYED_BAR, BAR_Y, UI_Y,
                           DESTROYED_TOP_SOURCE_Y, DESTROYED_UI_SOURCE_Y,
                           CHARACTER_X, CHARACTER_Y, CHARACTER_SCALE, MOUTH_OFFSET_X, MOUTH_OFFSET_Y)
from iluminacion import RitmoMusical, LucesBar
from logica_reacciones import elegir_reaccion, estado_batido, BATIDO_NORMAL_MS, SOBREBATIDO_MS

pygame.init()
pygame.mixer.music.set_volume(0.2)

# Dimensiones de la ventana
WIDTH = 1000
HEIGHT = 563

try:
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
except pygame.error:
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Jonathan Hasta La Ultima Copa")

# BOTONES
botones = {
    "echar": pygame.Rect(100, 460, 240, 70),
    "batir": pygame.Rect(382, 460, 240, 70),
    "servir": pygame.Rect(664, 460, 240, 70)
}

# Duración de la respuesta visual tras un clic o una tecla.
BOTON_PRESION_MS = 170
botones_pulsados_hasta = {nombre: 0 for nombre in botones}
texto_hud = pygame.font.Font(None, 23)
texto_hud_pequeno = pygame.font.Font(None, 20)

clock = pygame.time.Clock()

# Rutas de los recursos
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
BACKGROUND_DIR = ASSETS_DIR / "backgrounds"
BOTTLES_DIR = ASSETS_DIR / "bottles"
MUSIC_DIR = ASSETS_DIR / "music"

# Cargar icono de la ventana
icon = pygame.image.load(
    ASSETS_DIR / "logo.png"
).convert_alpha()

# Establecer icono
pygame.display.set_icon(icon)

background = pygame.image.load(
    BACKGROUND_DIR / "fondo.png"
).convert()

background = pygame.transform.scale(
    background, (WIDTH, HEIGHT)
)

# La iluminación original del fondo es permanente. Los efectos son aditivos.
ritmo_musical = RitmoMusical(MUSIC_DIR / "rhythm.json")
luces_bar = LucesBar()

# =====================================
# CARGAR BARTENDER
# =====================================

# Configuración de rutas, escala, cintura y boca: config_visual.py.
# El recurso antiguo se usa exclusivamente si falta el PNG base.
try:
    bartender = pygame.transform.scale(pygame.image.load(
        ASSETS_DIR / "characters" / "Jonathan.png").convert_alpha(), (300, 277))
except (OSError, pygame.error):
    bartender = pygame.Surface((1,1),pygame.SRCALPHA)
# Rectángulo clásico del servicio: se conserva para restaurar exactamente
# la animación previa de agarrar la copa y beberla.
bartender_rect = bartender.get_rect(topleft=(705, 104))
try:
    bartender_frames = [
        pygame.image.load(ASSETS_DIR / "characters" / "Jonathan1.png").convert_alpha(),
        pygame.image.load(ASSETS_DIR / "characters" / "Jonathan2.png").convert_alpha(),
        pygame.image.load(ASSETS_DIR / "characters" / "Jonathan3.png").convert_alpha(),
    ]
    bartender_frames = [pygame.transform.scale(img, (300, 277)) for img in bartender_frames]
except (OSError, pygame.error):
    bartender_frames = [bartender, bartender, bartender]
banco_reacciones = BancoReacciones(ASSETS_DIR, fallback=bartender, manifest=SPRITES_MANIFEST)

# Separar el fondo de su mostrador y UI sin modificar sus píxeles originales.
barra_normal = background.subsurface((0,BAR_Y,WIDTH,HEIGHT-BAR_Y)).copy()
try:
    source = pygame.image.load(str(DESTROYED_BAR)).convert()
    sw,sh=source.get_size()
    sy=min(sh-2,max(1,round(DESTROYED_TOP_SOURCE_Y*sh/768)))
    ey=min(sh,max(sy+1,round(DESTROYED_UI_SOURCE_Y*sh/768)))
    background_destroyed=background.copy()
    background_destroyed.blit(pygame.transform.scale(source.subsurface((0,0,sw,sy)),(WIDTH,BAR_Y)),(0,0))
    background_destroyed.blit(pygame.transform.scale(source.subsurface((0,sy,sw,ey-sy)),(WIDTH,UI_Y-BAR_Y)),(0,BAR_Y))
    barra_destruida=background_destroyed.subsurface((0,BAR_Y,WIDTH,HEIGHT-BAR_Y)).copy()
except (OSError, pygame.error) as exc:
    print("Fondo destruido no disponible; se conservará el normal:",exc)
    background_destroyed=background
    barra_destruida=barra_normal

sonido_batido = pygame.mixer.Sound(
    ASSETS_DIR / "effects" / "shake.mp3"
)

sonido_servir = pygame.mixer.Sound(
    ASSETS_DIR / "effects" / "bloxy-cola.mp3"
)

sonido_vertido = pygame.mixer.Sound(
    ASSETS_DIR / "effects" / "pour.mp3"
)

bafle = pygame.image.load(
    ASSETS_DIR / "Bafle.png"
).convert_alpha()

# Dimensiones originales de visualización
BAFLE_WIDTH = 150
BAFLE_HEIGHT = 125

bafle = pygame.transform.smoothscale(
    bafle, (BAFLE_WIDTH, BAFLE_HEIGHT)
)

# Guardar imagen original para las animaciones
bafle_original = bafle.copy()

# Posición del bafle
bafle_rect = bafle.get_rect(
    topleft=(50, 300)
)

# Crear cola de reproducción
cola_musica = Cola()

# Evento que detecta cuando termina una canción
MUSIC_END = pygame.USEREVENT + 1

pygame.mixer.music.set_endevent(MUSIC_END)

# =====================================
# CARGAR BOTELLAS
# =====================================

# Nombre, X, Y, ancho, alto
# Nombre, X, Y, ancho, alto
# Nombre, X, Y, ancho, alto
bottle_data = [

    # Fila superior
    ("SmirnoffTamarindo", 155, 65, 114, 115),
    ("Cachaza",           258, 109, 69, 66),
    ("buchana",           333, 97, 80, 78),
    ("BlueLabel",         419, 74, 67, 97),
    ("Baileys",           482, 88, 95, 85),
    ("Bacardi",           573, 75, 65, 97),
    ("amarillon",         644, 85, 78, 87),

    # Fila intermedia
    ("Ron",               155, 204, 88, 87),
    ("Poker",             225, 181, 110, 115),
    ("Nectar",            313, 206, 93, 86),
    ("FourLoko",          413, 228, 46, 60),
    ("lambrusco",         478, 189, 67, 100),
    ("CocaCola",          543, 200, 86, 92),
    ("cariñoso",          626, 190, 73, 101),

    # Elementos inferiores: sin cambios
    ("Limones",           230, 317, 105, 96),
    ("TasaHielo",         328, 316, 112, 101)
    # ("CocteleraSinTapa",  573, 336, 89, 81)
    # ("Coctelera",         573, 297, 89, 120)
]

coctelera_cerrada = pygame.image.load(
    BOTTLES_DIR / "Coctelera.png"
).convert_alpha()

coctelera_cerrada = pygame.transform.smoothscale(
    coctelera_cerrada, (89, 120)
)

# Cargar imágenes y crear sus rectángulos
bottle_images = []
bottle_rects = []

for name, x, y, width, height in bottle_data:

    image = pygame.image.load(
        BOTTLES_DIR / ("carinoso.png" if name == "cariñoso" else f"{name}.png")
    ).convert_alpha()

    image = pygame.transform.smoothscale(
        image, (width, height)
    )

    bottle_images.append(image)

    rect = image.get_rect(
        topleft=(x, y)
    )

    bottle_rects.append(rect)

# =====================================
# OBJETOS ESPECIALES
# =====================================

hielo = pygame.image.load(
    BOTTLES_DIR / "hielo.png"
).convert_alpha()

hielo = pygame.transform.smoothscale(
    hielo, (30, 30)
)

rodaja_limon = pygame.image.load(
    BOTTLES_DIR / "rodajaLimon.png"
).convert_alpha()

rodaja_limon = pygame.transform.smoothscale(
    rodaja_limon, (28, 28)
)

# Copa existente: durante el servicio asciende hasta la boca del nuevo sprite.
try:
    copa_servicio = pygame.image.load(BOTTLES_DIR / "Copa.png").convert_alpha()
    copa_servicio = pygame.transform.scale(copa_servicio,(42,64))
except (OSError, pygame.error):
    copa_servicio = coctelera_cerrada

DURACION_CAIDA = 400

coctelera_sin_tapa = pygame.image.load(
    BOTTLES_DIR / "CocteleraSinTapa.png"
).convert_alpha()

coctelera_sin_tapa = pygame.transform.smoothscale(
    coctelera_sin_tapa, (89, 81)
)

# =====================================
# SELECCION DE BEBIDAS
# =====================================

cola_bebidas = ColaCircular()
mezcla = []

# Elementos que pueden agregarse a la mezcla
bebidas_seleccionables = [
    name for name, x, y, width, height in bottle_data
    if name not in ["CocteleraSinTapa"]
]

for bebida in bebidas_seleccionables:
    cola_bebidas.encolar(bebida)

# Relacionar cada nombre con su posicion en bottle_data
bottle_indices = {
    name: i
    for i, (name, x, y, width, height) in enumerate(bottle_data)
}

# ANIMACION DE VERTIDO
animacion_vertido = None

DURACION_INCLINACION = 350
DURACION_VERTIDO = 650
DURACION_REGRESO = 350

animacion_batido = None
mezcla_batida = False

DURACION_BATIDO = BATIDO_NORMAL_MS
# Identifica qué dispositivo sostiene BATIR; liberar uno no cancela el otro.
fuentes_batido = set()

ESCALA_SELECCION = 1.25
ESCALA_VERTIDO = 1.45

# PUNTOS DE LA ANIMACION
PUNTO_VERTIDO = (617, 290)
PUNTO_LIQUIDO = (617, 345)

animacion_servir = None
servicio_completado = False
animacion_reaccion = None
puntuacion_ultima_mezcla = None

COCTELERA_X_INICIAL = 573
COCTELERA_X_SERVIR = 820
COCTELERA_Y = 336

DURACION_DESPLAZAMIENTO = 500
DURACION_SERVICIO = 4000

coctelera_x = COCTELERA_X_INICIAL

def echar_ingrediente():

    global animacion_vertido

    if (animacion_vertido is not None or animacion_batido is not None
            or animacion_servir is not None or mezcla_batida
            or servicio_completado or animacion_reaccion is not None):
        return

    ingrediente = cola_bebidas.obtener_actual()

    if ingrediente is None:
        return

    i = bottle_indices[ingrediente]
    rect = bottle_rects[i]

    # Animaciones especiales: hielo y limón
    if ingrediente in ["TasaHielo", "Limones"]:

        animacion_vertido = {
            "ingrediente": ingrediente,
            "indice": i,
            "inicio": pygame.time.get_ticks(),
            "tipo": "objeto",
            "agregar_mezcla": True
        }

        return

    # Posicion inicial de la boquilla con la escala de seleccion
    alto = int(rect.height * ESCALA_SELECCION)

    boquilla_inicial = (
        rect.centerx,
        rect.centery - alto // 2
    )

    # Determinar hacia donde se inclina la botella
# Determinar hacia donde se inclina la botella
    angulo = -115

    # Desplazamiento especial para algunas botellas
    botellas_medio = [
        "Cachaza",
        "Ron",
        "Nectar",
        "CocaCola",
        "cariñoso"
    ]

    botellas_alto = [
        "SmirnoffTamarindo",
        "Poker"
    ]

    if ingrediente in botellas_medio:
        desplazamiento_x = 10
    elif ingrediente in botellas_alto:
        desplazamiento_x = 15
    else:
        desplazamiento_x = 0

    animacion_vertido = {
        "ingrediente": ingrediente,
        "indice": i,
        "inicio": pygame.time.get_ticks(),
        "boquilla_inicial": boquilla_inicial,
        "angulo": angulo,
        "desplazamiento_x": desplazamiento_x,
        "tipo": "botella",
        "agregar_mezcla": True,
        "sonido_iniciado": False
    }

def draw_buttons():
    """Superposición pixel-art sobre los botones que ya existen en fondo.png."""
    ahora = pygame.time.get_ticks()
    for nombre, boton in botones.items():
        if ahora < botones_pulsados_hasta[nombre] or (nombre == "batir" and animacion_batido is not None and fuentes_batido):
            area = boton.inflate(-12, -13)
            # Hundimiento de los píxeles originales del botón, no un botón nuevo.
            original = background.subsurface(area).copy()
            screen.blit(original, (area.x, area.y + 2))
            oscurecer = pygame.Surface(area.size, pygame.SRCALPHA)
            oscurecer.fill((66, 30, 2, 102))
            screen.blit(oscurecer, area)
            pygame.draw.rect(screen, (255, 222, 101), area, 2,
                             border_radius=10)

def dibujar_con_pivote(imagen, escala, angulo, pivote):

    # Escalar imagen
    width = int(imagen.get_width() * escala)
    height = int(imagen.get_height() * escala)

    imagen_escalada = pygame.transform.smoothscale(
        imagen, (width, height)
    )

    # Rotar imagen
    imagen_rotada = pygame.transform.rotate(
        imagen_escalada, angulo
    )

    # Calcular posicion del pivote despues de rotar
    radianes = math.radians(angulo)

    dx = 0
    dy = -height / 2

    pivote_x = (
        imagen_rotada.get_width() / 2
        + dx * math.cos(radianes)
        + dy * math.sin(radianes)
    )

    pivote_y = (
        imagen_rotada.get_height() / 2
        - dx * math.sin(radianes)
        + dy * math.cos(radianes)
    )

    # Ubicar la imagen manteniendo fijo el pivote
    rect = imagen_rotada.get_rect(
        topleft=(
            round(pivote[0] - pivote_x),
            round(pivote[1] - pivote_y)
        )
    )

    screen.blit(imagen_rotada, rect)

def actualizar_animacion():

    global animacion_vertido

    if animacion_vertido is None:
        return

    tiempo = pygame.time.get_ticks() - animacion_vertido["inicio"]

    if animacion_vertido["tipo"] == "objeto":
        tiempo_total = DURACION_CAIDA

    else:
        tiempo_total = (
            DURACION_INCLINACION
            + DURACION_VERTIDO
            + DURACION_REGRESO
        )

        # Iniciar sonido cuando comienza a salir el líquido
        if (
            tiempo >= DURACION_INCLINACION
            and tiempo < DURACION_INCLINACION + DURACION_VERTIDO
            and not animacion_vertido["sonido_iniciado"]
        ):
            sonido_vertido.play()
            animacion_vertido["sonido_iniciado"] = True

        # Detener sonido cuando termina el vertido
        if tiempo >= DURACION_INCLINACION + DURACION_VERTIDO:
            sonido_vertido.stop()

    if tiempo >= tiempo_total:

        ingrediente = animacion_vertido["ingrediente"]

        if animacion_vertido["agregar_mezcla"]:
            mezcla.append(ingrediente)

            print("Ingrediente agregado:", ingrediente)
            print("Mezcla actual:", mezcla)

        animacion_vertido = None

def draw_bottle_animation():

    if animacion_vertido is None:
        return

    if animacion_vertido["tipo"] != "botella":
        return

    tiempo = pygame.time.get_ticks() - animacion_vertido["inicio"]

    inicio = animacion_vertido["boquilla_inicial"]
    destino = PUNTO_VERTIDO

    angulo_final = animacion_vertido["angulo"]

    # INCLINACION
    if tiempo < DURACION_INCLINACION:

        progreso = tiempo / DURACION_INCLINACION

        angulo = angulo_final * progreso

        x = inicio[0] + (destino[0] - inicio[0]) * progreso
        y = inicio[1] + (destino[1] - inicio[1]) * progreso

        escala = ESCALA_SELECCION + (
            ESCALA_VERTIDO - ESCALA_SELECCION
        ) * progreso

    # VERTIDO
    elif tiempo < DURACION_INCLINACION + DURACION_VERTIDO:

        angulo = angulo_final
        x, y = destino
        escala = ESCALA_VERTIDO

    # REGRESO
    else:

        progreso = (
            tiempo - DURACION_INCLINACION - DURACION_VERTIDO
        ) / DURACION_REGRESO

        angulo = angulo_final * (1 - progreso)

        x = destino[0] + (inicio[0] - destino[0]) * progreso
        y = destino[1] + (inicio[1] - destino[1]) * progreso

        escala = ESCALA_VERTIDO + (
            ESCALA_SELECCION - ESCALA_VERTIDO
        ) * progreso

    # Obtener botella
    i = animacion_vertido["indice"]
    imagen = bottle_images[i]

    # Dibujar botella usando la boquilla como pivote
    desplazamiento_x = animacion_vertido["desplazamiento_x"]

    dibujar_con_pivote(
        imagen,
        escala,
        angulo,
        (x + desplazamiento_x, y)
    )

def draw_objeto_cayendo():

    if animacion_vertido is None:
        return

    if animacion_vertido["tipo"] != "objeto":
        return

    tiempo = pygame.time.get_ticks() - animacion_vertido["inicio"]

    progreso = min(tiempo / DURACION_CAIDA, 1)

    # Seleccionar imagen
    if animacion_vertido["ingrediente"] == "TasaHielo":
        imagen = hielo
    else:
        imagen = rodaja_limon

    # Trayectoria de caída
    inicio = (PUNTO_LIQUIDO[0], 220)
    final = PUNTO_LIQUIDO

    x = inicio[0] + (final[0] - inicio[0]) * progreso
    y = inicio[1] + (final[1] - inicio[1]) * progreso

    # Desaparecer gradualmente al llegar
    alpha = 255

    if progreso > 0.8:
        alpha = int(255 * (1 - progreso) / 0.2)

    objeto = imagen.copy()
    objeto.set_alpha(max(0, alpha))

    rect = objeto.get_rect(
        center=(int(x), int(y))
    )

    screen.blit(objeto, rect)

def draw_lighting():
    activo = musica_cargada and not musica_pausada
    pulso = ritmo_musical.pulso(pygame.time.get_ticks(), activo)
    luces_bar.dibujar(screen, activo, pulso)


def draw_coctelera():

    # SERVICIO
    if animacion_servir is not None:
        tiempo = pygame.time.get_ticks() - animacion_servir["inicio"]

        if tiempo < DURACION_DESPLAZAMIENTO:
            progreso = tiempo / DURACION_DESPLAZAMIENTO

            x = COCTELERA_X_INICIAL + (
                COCTELERA_X_SERVIR - COCTELERA_X_INICIAL
            ) * progreso

            screen.blit(coctelera_sin_tapa, (int(x), COCTELERA_Y))

        return

    # BATIDO
    if animacion_batido is not None:

        tiempo = pygame.time.get_ticks() - animacion_batido

        desplazamiento_x = math.sin(tiempo * 0.06) * 5
        desplazamiento_y = math.sin(tiempo * 0.04) * 7
        angulo = math.sin(tiempo * 0.09) * 9

        imagen = pygame.transform.rotate(
            coctelera_cerrada,
            angulo
        )

        rect = imagen.get_rect(
            center=(
                617 + desplazamiento_x,
                357 + desplazamiento_y
            )
        )

        screen.blit(imagen, rect)
        return

    # ESTADO NORMAL O SERVICIO COMPLETADO
    screen.blit(
        coctelera_sin_tapa,
        (coctelera_x, COCTELERA_Y)
    )

def draw_bartender():
    now = pygame.time.get_ticks()
    if animacion_reaccion is not None:
        animacion_reaccion.dibujar(screen, bartender, bartender_rect, now)
        return None

    # Restauración exacta de la animación clásica de servicio: solo se revierte
    # el agarre de la copa, el acercamiento a la boca y la acción de beber.
    if animacion_servir is not None:
        tiempo = (now - animacion_servir["inicio"] - DURACION_DESPLAZAMIENTO)
        imagen = bartender
        if 0 <= tiempo < DURACION_SERVICIO:
            if tiempo < 400:
                imagen = bartender_frames[0]
            elif tiempo < 900:
                imagen = bartender_frames[1]
            elif tiempo < 3100:
                imagen = bartender_frames[2]
            elif tiempo < 3600:
                imagen = bartender_frames[1]
            else:
                imagen = bartender_frames[0]
        screen.blit(imagen, bartender_rect)
        return None

    return banco_reacciones.draw_idle(screen, now, 0)


def draw_serving_cup(mouth):
    if animacion_servir is None or mouth is None:
        return
    t=pygame.time.get_ticks()-animacion_servir["inicio"]-DURACION_DESPLAZAMIENTO
    if t<0:
        return
    u=max(0,min(1,t/650))*max(0,min(1,(DURACION_SERVICIO-t)/650))
    x=COCTELERA_X_SERVIR+20+(mouth[0]-COCTELERA_X_SERVIR-20)*u
    y=BAR_Y-12+(mouth[1]+16-(BAR_Y-12))*u
    image=pygame.transform.rotate(copa_servicio, -35*u)
    screen.blit(image,image.get_rect(center=(round(x),round(y))))


def draw_bafle():
    """Parlante animado mientras se reproduce música, estático en pausa."""
    reproduciendo = musica_cargada and not musica_pausada
    pulso = ritmo_musical.pulso(pygame.time.get_ticks(), reproduciendo)
    escala = 1 + 0.035 * pulso
    angulo = 0
    imagen = pygame.transform.smoothscale(bafle_original, (
        int(BAFLE_WIDTH * escala), int(BAFLE_HEIGHT * escala)))
    if angulo:
        imagen = pygame.transform.rotate(imagen, angulo)
    screen.blit(imagen, imagen.get_rect(center=bafle_rect.center))
    if reproduciendo:
        ondas = pygame.Surface((200, 135), pygame.SRCALPHA)
        for j in range(3):
            r = 23 + j * 11 + int(7 * pulso)
            alpha = int((45 + 110 * pulso) * (1 - j * .22))
            pygame.draw.arc(ondas, (255, 190, 85, alpha), (100-r, 63-r, r*2, r*2), -.8, .8, 2)
        screen.blit(ondas, (bafle_rect.centerx - 100, bafle_rect.centery - 63))

    # Indicador pixelado: refleja el mismo booleano que controla iluminación.
    color = (99, 231, 128) if reproduciendo else (222, 107, 100)
    texto = "MUSICA ON" if reproduciendo else "MUSICA OFF"
    etiqueta = texto_hud_pequeno.render(texto, False, color)
    marco = pygame.Rect(62, 286, etiqueta.get_width() + 12, 22)
    pygame.draw.rect(screen, (31, 28, 27), marco)
    pygame.draw.rect(screen, color, marco, 1)
    screen.blit(etiqueta, (marco.x + 6, marco.y + 3))


musica_pausada = False
musica_cargada = False
cancion_pendiente = False


def alternar_musica():
    """Barra espaciadora. No pausa el juego, solo audio y luces."""
    global musica_pausada, cancion_pendiente
    musica_pausada = not musica_pausada
    if musica_pausada:
        pygame.mixer.music.pause()
        ritmo_musical.pausar(pygame.time.get_ticks())
    elif cancion_pendiente or not musica_cargada:
        cancion_pendiente = False
        reproducir_siguiente()
    else:
        pygame.mixer.music.unpause()
        ritmo_musical.reanudar(pygame.time.get_ticks())


def cargar_canciones():

    canciones = []

    for archivo in MUSIC_DIR.iterdir():

        if archivo.suffix.lower() in [".ogg", ".mp3", ".wav"]:
            canciones.append(archivo)

    canciones.sort()

    for cancion in canciones:
        cola_musica.encolar(cancion)

def reproducir_siguiente():
    global musica_cargada

    # Si la cola está vacía, volver a cargar las canciones
    if cola_musica.esta_vacia():
        cargar_canciones()

    # Extraer la primera canción
    cancion = cola_musica.desencolar()

    # Reproducirla si existe
    if cancion is not None:

        pygame.mixer.music.load(str(cancion))
        pygame.mixer.music.play()
        musica_cargada = True
        ritmo_musical.empezar(cancion.name, pygame.time.get_ticks())
    else:
        musica_cargada = False

def iniciar_batido():
    global animacion_batido

    if animacion_vertido is not None or animacion_servir is not None:
        return
    if servicio_completado or animacion_reaccion is not None:
        return
    if len(mezcla) == 0:
        return

    if animacion_batido is not None or mezcla_batida:
        return

    animacion_batido = pygame.time.get_ticks()
    sonido_batido.play(loops=-1)

def iniciar_servir():
    global animacion_servir

    if animacion_vertido is not None or animacion_batido is not None:
        return
    if animacion_reaccion is not None:
        return
    if not mezcla_batida:
        return

    if servicio_completado or animacion_servir is not None:
        return

    animacion_servir = {
        "inicio": pygame.time.get_ticks(),
        "sonido_iniciado": False
    }

def actualizar_servir():
    global animacion_servir
    global servicio_completado, coctelera_x
    global animacion_reaccion, puntuacion_ultima_mezcla

    if animacion_servir is None:
        return

    tiempo = pygame.time.get_ticks() - animacion_servir["inicio"]

    if (
        tiempo >= DURACION_DESPLAZAMIENTO
        and not animacion_servir["sonido_iniciado"]
    ):
        sonido_servir.play(loops=-1)
        animacion_servir["sonido_iniciado"] = True

    tiempo_total = DURACION_DESPLAZAMIENTO + DURACION_SERVICIO

    if tiempo >= tiempo_total:
        sonido_servir.stop()

        animacion_servir = None
        servicio_completado = True
        coctelera_x = COCTELERA_X_SERVIR

        print("Animacion ejecutada: Servir")

        mezcla_evaluable = [ingrediente for ingrediente in mezcla
                            if ingrediente != "TasaHielo"]
        if mezcla_evaluable:
            propiedades = calcular_propiedades(mezcla_evaluable)
            puntuacion = calcular_puntuacion(mezcla_evaluable, propiedades)
        else:
            propiedades = calcular_propiedades([])
            puntuacion = 0.0

        puntuacion_ultima_mezcla = puntuacion
        tipo = elegir_reaccion(mezcla, propiedades, puntuacion)
        animacion_reaccion = ReaccionVisual(tipo, pygame.time.get_ticks(), banco_reacciones)
        print("Propiedades:", propiedades)
        print("Puntuación:", round(puntuacion, 2))
        print("Reacción de Jonathan:", tipo)


def actualizar_batido():
    global animacion_batido, mezcla_batida, animacion_reaccion, servicio_completado, puntuacion_ultima_mezcla

    if animacion_batido is None:
        return

    tiempo = pygame.time.get_ticks() - animacion_batido

    estado = estado_batido(tiempo, bool(fuentes_batido))
    if estado == "explosion":
        sonido_batido.stop()
        animacion_batido = None
        servicio_completado = True
        mezcla_batida = False
        puntuacion_ultima_mezcla = None
        tipo = elegir_reaccion(mezcla, None, None, sobrebatido=True)
        animacion_reaccion = ReaccionVisual(tipo, pygame.time.get_ticks(), banco_reacciones)
        fuentes_batido.clear()
    elif estado == "listo":
        sonido_batido.stop()
        animacion_batido = None
        mezcla_batida = True



def draw_liquido():

    if animacion_vertido is None:
        return

    if animacion_vertido["tipo"] != "botella":
        return

    tiempo = pygame.time.get_ticks() - animacion_vertido["inicio"]

    # El líquido solo aparece durante el vertido
    if not (
        DURACION_INCLINACION <= tiempo <
        DURACION_INCLINACION + DURACION_VERTIDO
    ):
        return

    # Obtener el ingrediente y su color
    i = animacion_vertido["indice"]
    nombre = bottle_data[i][0]

    color = ingredientes[nombre]["Color"]

    # Punto donde sale el líquido
    inicio = PUNTO_VERTIDO

    # Punto donde llega el líquido
    final = PUNTO_LIQUIDO

    # Animación del chorro
    progreso = (
        tiempo - DURACION_INCLINACION
    ) / DURACION_VERTIDO

    grosor = int(5 + 2 * abs(math.sin(progreso * 15)))

    # Crear superficie transparente
    liquido = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    # Color con transparencia (alfa = 170)
    color_liquido = (*color, 170)

    # Dibujar chorro
    pygame.draw.line(
        liquido,
        color_liquido,
        inicio,
        final,
        grosor
    )
    screen.blit(liquido, (0, 0))



def draw_bottles(shelves=None):

    seleccionada = cola_bebidas.obtener_actual()

    for i in range(len(bottle_images)):
        if shelves is not None and (i < 14) != shelves:
            continue

        if (
            animacion_vertido is not None
            and i == animacion_vertido["indice"]
            and animacion_vertido["tipo"] == "botella"
        ):
            continue

        if seleccionada is not None and bottle_indices[seleccionada] == i:

            imagen = bottle_images[i]
            rect = bottle_rects[i]

            width = int(rect.width * ESCALA_SELECCION)
            height = int(rect.height * ESCALA_SELECCION)

            imagen_seleccionada = pygame.transform.smoothscale(
                imagen, (width, height)
            )

            rect_seleccionado = imagen_seleccionada.get_rect(
                center=rect.center
            )

            screen.blit(imagen_seleccionada, rect_seleccionado)

        else:

            screen.blit(bottle_images[i], bottle_rects[i])


def mostrar_resultado():
    if animacion_reaccion is None:
        return

    # Dos renglones legibles y discretos, siempre fuera de los botones.
    zona = pygame.Rect(325, 408, 350, 45)
    panel = pygame.Surface(zona.size, pygame.SRCALPHA)
    panel.fill((19, 15, 12, 225))
    screen.blit(panel, zona)
    pygame.draw.rect(screen, (242, 184, 84), zona, 1)
    resultado = texto_hud.render(animacion_reaccion.etiqueta, False,
                                (255, 203, 104))
    aviso = texto_hud_pequeno.render(
        ("Presiona ESC para volver a intentar" if animacion_reaccion.terminada(pygame.time.get_ticks())
         else "Jonathan está reaccionando..."), False, (255, 234, 188))
    screen.blit(resultado, resultado.get_rect(center=(zona.centerx, zona.y + 13)))
    screen.blit(aviso, aviso.get_rect(center=(zona.centerx, zona.y + 32)))


def controles_libres():
    return (animacion_vertido is None and animacion_batido is None
            and animacion_servir is None and not servicio_completado
            and animacion_reaccion is None)


def ejecutar_accion(nombre):
    """Único punto de entrada para teclado y clic, con idénticas reglas."""
    if nombre not in botones:
        return False
    # La pulsación se muestra incluso si la acción no cumple requisitos.
    # El clic y el teclado pasan exactamente por este mismo controlador.
    botones_pulsados_hasta[nombre] = pygame.time.get_ticks() + BOTON_PRESION_MS
    if not controles_libres():
        return False

    if nombre == "echar":
        if mezcla_batida or cola_bebidas.obtener_actual() is None:
            return False
        echar_ingrediente()
    elif nombre == "batir":
        if not mezcla or mezcla_batida:
            return False
        iniciar_batido()
    elif nombre == "servir":
        if not mezcla_batida:
            return False
        iniciar_servir()

    return True


def reiniciar_turno():
    """ESC reinicia el turno terminado; el escenario normal se restaura al quitar la reacción."""
    global animacion_vertido, animacion_batido, animacion_servir
    global mezcla_batida, servicio_completado, coctelera_x
    global animacion_reaccion, puntuacion_ultima_mezcla

    if (animacion_reaccion is None or
            not animacion_reaccion.terminada(pygame.time.get_ticks())):
        return False

    sonido_vertido.stop()
    sonido_batido.stop()
    sonido_servir.stop()
    animacion_vertido = None
    animacion_batido = None
    animacion_servir = None
    animacion_reaccion = None
    fuentes = globals().get('fuentes_batido')
    if hasattr(fuentes, 'clear'):
        fuentes.clear()
    mezcla.clear()
    mezcla_batida = False
    servicio_completado = False
    coctelera_x = COCTELERA_X_INICIAL
    puntuacion_ultima_mezcla = None
    cola_bebidas.frente = primera_bebida
    for nombre in botones_pulsados_hasta:
        botones_pulsados_hasta[nombre] = 0
    return True


def draw_scene():
    now=pygame.time.get_ticks()
    r=animacion_reaccion
    destroyed=r is not None and r.destruido(now)
    scene=background_destroyed if destroyed else background
    bar=barra_destruida if destroyed else barra_normal
    # 1. Escenario y estantes. Las botellas originales no se duplican tras la explosión.
    screen.blit(scene,(0,0))
    if not destroyed:
        draw_bottles(shelves=True)
    if r is not None:
        r.fondo_efectos(screen,now)
    # 2. Jonathan completo; su cuerpo puede subir o caer libremente.
    mouth=draw_bartender()
    # 3. El mostrador tapa el cuerpo por oclusión real. UI y utilería por delante.
    screen.blit(bar,(0,BAR_Y))
    draw_bafle()
    if not destroyed:
        draw_bottles(shelves=False)
        draw_liquido()
        draw_objeto_cayendo()
        draw_coctelera()
        draw_bottle_animation()
        draw_lighting()
    # 4. Efectos frontales, vibración de escena y HUD fijo.
    if r is not None:
        r.dibujar_frente(screen,now)
        dx,dy=r.vibracion(now)
        if dx or dy:
            zone=pygame.Rect(0,0,WIDTH,UI_Y)
            copy=screen.subsurface(zone).copy()
            screen.set_clip(zone)
            screen.blit(scene,(0,0))
            screen.blit(copy,(dx,dy))
            screen.set_clip(None)
        r.overlay(screen,now,"flash")
    # Restituir franja de controles en todas las reacciones, salvo flash total.
    screen.blit(background.subsurface((0,UI_Y,WIDTH,HEIGHT-UI_Y)),(0,UI_Y))
    draw_buttons()
    mostrar_resultado()
    if r is not None and r.tipo=="explosion" and 740<=r.elapsed(now)<825:
        r.overlay(screen,now,"flash")


# =====================================
# BUCLE PRINCIPAL
# =====================================
primera_bebida = cola_bebidas.frente

def run():
    global cancion_pendiente
    reproducir_siguiente()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == MUSIC_END:
                if musica_pausada:
                    cancion_pendiente = True
                else:
                    reproducir_siguiente()

            elif event.type == pygame.KEYDOWN and not getattr(event, "repeat", 0):
                if event.key == pygame.K_SPACE:
                    # Solo acción de Pygame; no tiene foco HTML ni scroll.
                    alternar_musica()
                elif event.key == pygame.K_ESCAPE:
                    reiniciar_turno()
                elif event.key == pygame.K_z:
                    ejecutar_accion("echar")
                elif event.key == pygame.K_x:
                    if ejecutar_accion("batir"):
                        fuentes_batido.add("teclado")
                elif event.key == pygame.K_c:
                    ejecutar_accion("servir")
                elif controles_libres():
                    if event.key == pygame.K_RIGHT:
                        cola_bebidas.siguiente()
                    elif event.key == pygame.K_LEFT:
                        cola_bebidas.anterior()

            elif event.type == pygame.KEYUP and event.key == pygame.K_x:
                fuentes_batido.discard("teclado")

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                fuentes_batido.discard("raton")

            elif event.type == pygame.WINDOWFOCUSLOST:
                fuentes_batido.clear()

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for nombre, boton in botones.items():
                    if boton.collidepoint(event.pos):
                        if ejecutar_accion(nombre) and nombre == "batir":
                            fuentes_batido.add("raton")
                        break

        actualizar_animacion()
        actualizar_batido()
        actualizar_servir()
        draw_scene()
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    run()
