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
# =====================================
# ELEMENTOS GRÁFICOS PIXEL-ART Y MENÚ DE INICIO
# =====================================

def crear_placa_pixelart(ancho, alto):
    """Construye una placa dorada con remaches y bordes biselados al estilo de bar.jpg."""
    surf = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    # Paleta extraída de las placas de fondo.png / bar.jpg
    c_borde_ext = (24, 12, 5)
    c_borde_osc = (128, 72, 16)
    c_luz_sup   = (255, 232, 138)
    c_relleno   = (244, 186, 68)
    c_sombra_inf = (196, 132, 32)
    c_remache   = (166, 98, 22)

    corte = 10  # Esquinas ochavadas pixel-art
    puntos_ext = [
        (corte, 0), (ancho - corte, 0),
        (ancho, corte), (ancho, alto - corte),
        (ancho - corte, alto), (corte, alto),
        (0, alto - corte), (0, corte)
    ]
    pygame.draw.polygon(surf, c_borde_ext, puntos_ext)

    puntos_med = [
        (corte + 2, 3), (ancho - corte - 2, 3),
        (ancho - 3, corte + 2), (ancho - 3, alto - corte - 2),
        (ancho - corte - 2, alto - 3), (corte + 2, alto - 3),
        (3, alto - corte - 2), (3, corte + 2)
    ]
    pygame.draw.polygon(surf, c_borde_osc, puntos_med)

    puntos_int = [
        (corte + 4, 6), (ancho - corte - 4, 6),
        (ancho - 6, corte + 4), (ancho - 6, alto - corte - 4),
        (ancho - corte - 4, alto - 6), (corte + 4, alto - 6),
        (6, alto - corte - 4), (6, corte + 4)
    ]
    pygame.draw.polygon(surf, c_relleno, puntos_int)

    # Brillo superior y sombra inferior internos
    pygame.draw.line(surf, c_luz_sup, (corte + 5, 7), (ancho - corte - 5, 7), 3)
    pygame.draw.line(surf, c_sombra_inf, (corte + 5, alto - 8), (ancho - corte - 5, alto - 8), 3)

    # Remaches laterales
    for rx in (16, ancho - 17):
        ry = alto // 2
        pygame.draw.circle(surf, c_borde_ext, (rx, ry), 5)
        pygame.draw.circle(surf, c_remache, (rx, ry), 3)
        surf.set_at((rx - 1, ry - 1), c_luz_sup)

    return surf


def crear_panel_cantina(ancho, alto):
    """Crea un tablero de madera y terciopelo rojo con filigranas inspirado en fondo.png."""
    panel = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    # Marco exterior de madera oscura y dorada
    pygame.draw.rect(panel, (34, 15, 6), (0, 0, ancho, alto), border_radius=6)
    pygame.draw.rect(panel, (176, 102, 24), (4, 4, ancho - 8, alto - 8), 4, border_radius=4)
    pygame.draw.rect(panel, (245, 194, 82), (8, 8, ancho - 16, alto - 16), 2, border_radius=2)

    # Fondo interior carmesí texturizado con vetas horizontales pixel-art
    interior = pygame.Rect(12, 12, ancho - 24, alto - 24)
    pygame.draw.rect(panel, (124, 18, 18), interior)
    for y in range(interior.top, interior.bottom, 4):
        tono = (108, 14, 14) if (y // 4) % 2 == 0 else (136, 22, 22)
        pygame.draw.line(panel, tono, (interior.left, y), (interior.right - 1, y), 2)

    # Esquineros dorados pixel-art
    for cx, cy, sx, sy in [
        (16, 16, 1, 1),
        (ancho - 17, 16, -1, 1),
        (16, alto - 17, 1, -1),
        (ancho - 17, alto - 17, -1, -1),
    ]:
        pygame.draw.rect(panel, (245, 194, 82), (cx if sx == 1 else cx - 14, cy if sy == 1 else cy - 4, 15, 5))
        pygame.draw.rect(panel, (245, 194, 82), (cx if sx == 1 else cx - 4, cy if sy == 1 else cy - 14, 5, 15))
        pygame.draw.rect(panel, (176, 102, 24), (cx + 4 * sx, cy + 4 * sy, 6, 6))

    return panel


def crear_icono_tecla(texto_tecla, ancho_px=34):
    """Genera un sprite de tecla pixel-art para el manual."""
    alto_px = 28
    surf = pygame.Surface((ancho_px, alto_px), pygame.SRCALPHA)
    pygame.draw.rect(surf, (25, 16, 12), (0, 0, ancho_px, alto_px), border_radius=4)
    pygame.draw.rect(surf, (130, 115, 98), (2, 2, ancho_px - 4, alto_px - 4), border_radius=3)
    pygame.draw.rect(surf, (236, 222, 195), (2, 2, ancho_px - 4, alto_px - 7), border_radius=3)
    fuente_k = pygame.font.Font(None, 21)
    lbl = fuente_k.render(texto_tecla, False, (36, 20, 10))
    surf.blit(lbl, lbl.get_rect(center=(ancho_px // 2, (alto_px - 5) // 2 + 1)))
    return surf


def crear_icono_raton():
    """Sprite pixel-art de ratón con botón izquierdo resaltado en dorado."""
    surf = pygame.Surface((22, 28), pygame.SRCALPHA)
    pygame.draw.rect(surf, (25, 16, 12), (2, 0, 18, 28), border_radius=7)
    pygame.draw.rect(surf, (225, 210, 185), (4, 2, 14, 24), border_radius=6)
    # Clic izquierdo resaltado
    pygame.draw.rect(surf, (244, 186, 68), (4, 2, 7, 10), border_top_left_radius=6)
    pygame.draw.line(surf, (45, 25, 15), (11, 2), (11, 12), 2)
    pygame.draw.line(surf, (45, 25, 15), (4, 12), (17, 12), 2)
    return surf


# Precargar gráficos del menú y capacitación (con fuentes nítidas de alta legibilidad)
def cargar_fuente_nitida(tamano, negrita=False):
    """Carga una fuente limpia del sistema con respaldo seguro."""
    for nombre_fuente in ("consolas", "dejavusansmono", "couriernew"):
        ruta = pygame.font.match_font(nombre_fuente, bold=negrita)
        if ruta:
            return pygame.font.Font(ruta, tamano)
    return pygame.font.Font(None, tamano + 4)


fuente_titulo_menu = cargar_fuente_nitida(38, negrita=True)
fuente_subtitulo_menu = cargar_fuente_nitida(21, negrita=True)
fuente_boton_placa = cargar_fuente_nitida(22, negrita=True)
fuente_manual_titulo = cargar_fuente_nitida(28, negrita=True)
fuente_manual_sec = cargar_fuente_nitida(18, negrita=True)
fuente_manual_txt = cargar_fuente_nitida(15, negrita=True)
fuente_manual_desc = cargar_fuente_nitida(14, negrita=False)

placa_jugar = crear_placa_pixelart(310, 62)
placa_manual = crear_placa_pixelart(350, 62)
placa_volver = crear_placa_pixelart(250, 52)
panel_manual_bg = crear_panel_cantina(920, 468)

rect_btn_jugar = placa_jugar.get_rect(center=(WIDTH // 2, 338))
rect_btn_manual = placa_manual.get_rect(center=(WIDTH // 2, 412))
rect_btn_volver = placa_volver.get_rect(center=(WIDTH // 2, 504))

# Escalar logo si está disponible
try:
    logo_menu = pygame.transform.smoothscale(icon, (130, 130))
except Exception:
    logo_menu = None


def crear_icono_tecla(texto_tecla, ancho_px=34):
    """Genera un sprite de tecla nítido para la capacitación."""
    alto_px = 28
    surf = pygame.Surface((ancho_px, alto_px), pygame.SRCALPHA)
    pygame.draw.rect(surf, (25, 16, 12), (0, 0, ancho_px, alto_px), border_radius=4)
    pygame.draw.rect(surf, (130, 115, 98), (2, 2, ancho_px - 4, alto_px - 4), border_radius=3)
    pygame.draw.rect(surf, (242, 230, 206), (2, 2, ancho_px - 4, alto_px - 7), border_radius=3)
    fuente_k = cargar_fuente_nitida(14, negrita=True)
    lbl = fuente_k.render(texto_tecla, True, (36, 20, 10))
    surf.blit(lbl, lbl.get_rect(center=(ancho_px // 2, (alto_px - 5) // 2 + 1)))
    return surf


iconos_manual = {
    "flechas": (crear_icono_tecla("<-", 30), crear_icono_tecla("->", 30)),
    "Z": crear_icono_tecla("Z", 30),
    "X": crear_icono_tecla("X", 30),
    "C": crear_icono_tecla("C", 30),
    "ESC": crear_icono_tecla("ESC", 44),
    "SPACE": crear_icono_tecla("ESPACIO", 74),
    "MOUSE": crear_icono_raton(),
}

# Datos estructurados del ManualUsuario.md
MANUAL_CONTROLES = [
    ("Elegir bebida", "flechas", False, "Recorre las 14 bebidas y 2 adiciones."),
    ("Echar ingrediente", "Z", True, "Añade el ingrediente a la coctelera."),
    ("Batir mezcla", "X", True, "¡Cuidado con sobrebatir o explotará!"),
    ("Servir trago", "C", True, "Jonathan prueba la copa y reacciona."),
    ("Reiniciar turno", "ESC", False, "Disponible tras la reacción de Jonathan."),
    ("Música del bar", "SPACE", False, "Pausa o reanuda el audio y luces."),
]

MANUAL_PASOS = [
    ("1. SELECCIONAR", "Usa las flechas izq/der para elegir entre 16 ingredientes."),
    ("2. ECHAR", "Presiona Z o clic en ECHAR. Puedes mezclar tantos como quieras."),
    ("3. BATIR", "Mantén X o clic en BATIR hasta el punto justo sin pasarte."),
    ("4. SERVIR", "Presiona C o clic en SERVIR para ver la reacción de Jonathan."),
    ("5. REINICIAR", "Presiona ESC al terminar para experimentar otra receta."),
]


def dibujar_boton_placa(placa_base, rect, texto, hover=False, presionado=False):
    """Dibuja una placa estilo bar.jpg con efecto hover y hundimiento al pulsar."""
    desplazamiento_y = 2 if presionado else 0
    destino = rect.move(0, desplazamiento_y)
    screen.blit(placa_base, destino)

    if hover or presionado:
        brillo = pygame.Surface(rect.size, pygame.SRCALPHA)
        brillo.fill((255, 240, 170, 45) if hover and not presionado else (66, 30, 2, 85))
        screen.blit(brillo, destino)

    # Texto oscuro nítido estilo grabado en latón
    lbl = fuente_boton_placa.render(texto, True, (38, 18, 4))
    screen.blit(lbl, lbl.get_rect(center=(destino.centerx, destino.centery + 1)))


def draw_fondo_vivo_menu():
    """Renderiza el bar activo de fondo (Jonathan, botellas, bafle y luces)."""
    now = pygame.time.get_ticks()
    screen.blit(background, (0, 0))
    draw_bottles(shelves=True)
    banco_reacciones.draw_idle(screen, now, 0)
    screen.blit(barra_normal, (0, BAR_Y))
    draw_bafle()
    draw_bottles(shelves=False)
    screen.blit(coctelera_sin_tapa, (coctelera_x, COCTELERA_Y))
    draw_lighting()

    # Viñeta oscura para destacar el menú sin ocultar el bar
    velo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    velo.fill((16, 10, 6, 165))
    screen.blit(velo, (0, 0))



NOMBRES_BEBIDAS = {
    "SmirnoffTamarindo": "Smirnoff Tamarindo",
    "Cachaza": "Cachaza",
    "buchana": "Buchanan's",
    "BlueLabel": "Blue Label",
    "Baileys": "Baileys",
    "Bacardi": "Ron Bacardí",
    "amarillon": "Aguardiente Amarillo",
    "Ron": "Ron Viejo",
    "Poker": "Cerveza Poker",
    "Nectar": "Aguardiente Néctar",
    "FourLoko": "Four Loko",
    "lambrusco": "Vino Lambrusco",
    "CocaCola": "Coca-Cola",
    "cariñoso": "Vino Cariñoso",
    "Limones": "Limones",
    "TasaHielo": "Taza de Hielo",
}

placa_jugar = crear_placa_pixelart(340, 54)
placa_bodega = crear_placa_pixelart(340, 54)
placa_manual = crear_placa_pixelart(340, 54)
placa_volver = crear_placa_pixelart(250, 50)
panel_bodega_bg = crear_panel_cantina(930, 470)

rect_btn_jugar = placa_jugar.get_rect(center=(WIDTH // 2, 292))
rect_btn_bodega = placa_bodega.get_rect(center=(WIDTH // 2, 356))
rect_btn_manual = placa_manual.get_rect(center=(WIDTH // 2, 420))
rect_btn_volver = placa_volver.get_rect(center=(WIDTH // 2, 506))

# Fuente compacta dedicada para que la nota extra nunca se superponga con las barras
fuente_nota_ficha = cargar_fuente_nitida(12, negrita=False)

# Precalcular miniaturas uniformes de las 16 botellas/adiciones para la Bodega
miniaturas_bodega = []
for idx, (nombre_clave, _, _, _, _) in enumerate(bottle_data):
    img_orig = bottle_images[idx]
    w_o, h_o = img_orig.get_size()
    factor = min(46 / max(1, w_o), 58 / max(1, h_o))
    mini = pygame.transform.smoothscale(
        img_orig, (max(1, int(w_o * factor)), max(1, int(h_o * factor)))
    )
    nombre_mostrar = NOMBRES_BEBIDAS.get(nombre_clave, nombre_clave)
    miniaturas_bodega.append((mini, nombre_mostrar))

# Variables de control para la ficha de estadísticas al tocar una botella
ingrediente_inspeccionado = None  # Clave interna del ingrediente seleccionado (ej. "Ron")
tarjetas_bodega_rects = []        # Lista de tuplas (pygame.Rect, nombre_clave)
rect_cerrar_ficha = pygame.Rect(0, 0, 150, 38)


def obtener_stats_dinamicas(nombre_clave):
    """Lee en tiempo real los atributos desde data/ingredientes.py y game.py."""
    datos_raw = ingredientes.get(nombre_clave, {})
    color_liquido = datos_raw.get("Color", (244, 186, 68))

    atributos = []
    for k, v in datos_raw.items():
        if k == "Color":
            continue
        atributos.append((str(k), v))

    if nombre_clave == "TasaHielo":
        nota_extra = "Adición fresca: enfría la mezcla sin alterar alcohol."
    else:
        try:
            props = calcular_propiedades([nombre_clave])
            puntaje_solo = round(calcular_puntuacion([nombre_clave], props), 2)
            nota_extra = f"Puntuación base individual: {puntaje_solo} pts"
        except Exception:
            nota_extra = "Ingrediente especial de la cantina."

    return {
        "nombre": NOMBRES_BEBIDAS.get(nombre_clave, nombre_clave),
        "clave": nombre_clave,
        "color": color_liquido,
        "atributos": atributos,
        "nota": nota_extra,
    }


def draw_ficha_ingrediente(nombre_clave, mouse_pos):
    """Dibuja la ficha emergente con las estadísticas actualizadas sin superposición."""
    global rect_cerrar_ficha

    velo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    velo.fill((10, 6, 4, 175))
    screen.blit(velo, (0, 0))

    ficha = crear_panel_cantina(540, 410)
    ficha_rect = ficha.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 10))
    screen.blit(ficha, ficha_rect)

    info = obtener_stats_dinamicas(nombre_clave)

    idx = bottle_indices.get(nombre_clave, 0)
    img_botella = bottle_images[idx]
    w_o, h_o = img_botella.get_size()
    factor = min(74 / max(1, w_o), 105 / max(1, h_o))
    sprite_grande = pygame.transform.smoothscale(
        img_botella, (max(1, int(w_o * factor)), max(1, int(h_o * factor)))
    )

    vitrina = pygame.Rect(ficha_rect.left + 26, ficha_rect.top + 54, 125, 175)
    pygame.draw.rect(screen, (42, 16, 10), vitrina, border_radius=6)
    pygame.draw.rect(screen, (242, 184, 84), vitrina, 2, border_radius=6)
    screen.blit(sprite_grande, sprite_grande.get_rect(center=(vitrina.centerx, vitrina.centery - 12)))

    muestra_color = pygame.Rect(vitrina.left + 14, vitrina.bottom - 26, vitrina.width - 28, 14)
    pygame.draw.rect(screen, info["color"], muestra_color, border_radius=3)
    pygame.draw.rect(screen, (25, 12, 5), muestra_color, 1, border_radius=3)

    lbl_titulo = fuente_manual_sec.render(info["nombre"].upper(), True, (255, 212, 96))
    screen.blit(lbl_titulo, lbl_titulo.get_rect(center=(ficha_rect.centerx, ficha_rect.top + 28)))

    stats_x = vitrina.right + 20
    stats_y = ficha_rect.top + 54
    ancho_barra_max = ficha_rect.right - stats_x - 28

    if not info["atributos"]:
        lbl_vacio = fuente_manual_desc.render("Sin estadísticas numéricas registradas.", True, (240, 226, 204))
        screen.blit(lbl_vacio, (stats_x, stats_y))
        stats_y += 28
    else:
        for attr_nombre, attr_val in info["atributos"]:
            txt_stat = f"{attr_nombre}: {attr_val}"
            lbl_stat = fuente_manual_txt.render(txt_stat, True, (252, 238, 214))
            screen.blit(lbl_stat, (stats_x, stats_y))

            if isinstance(attr_val, (int, float)):
                barra_bg = pygame.Rect(stats_x, stats_y + 18, ancho_barra_max, 9)
                pygame.draw.rect(screen, (46, 14, 12), barra_bg, border_radius=3)
                pygame.draw.rect(screen, (165, 92, 24), barra_bg, 1, border_radius=3)

                escala_max = 100.0 if abs(attr_val) > 10 else 10.0
                proporcion = max(0.0, min(1.0, abs(float(attr_val)) / escala_max))
                ancho_fill = int((ancho_barra_max - 2) * proporcion)
                if ancho_fill > 0:
                    color_barra = (222, 95, 85) if attr_val < 0 else (244, 186, 68)
                    pygame.draw.rect(
                        screen, color_barra,
                        (barra_bg.x + 1, barra_bg.y + 1, ancho_fill, barra_bg.height - 2),
                        border_radius=2
                    )
                stats_y += 33
            else:
                stats_y += 24

    y_caja_nota = max(stats_y + 8, ficha_rect.bottom - 106)
    caja_nota = pygame.Rect(ficha_rect.left + 26, y_caja_nota, ficha_rect.width - 52, 38)
    pygame.draw.rect(screen, (78, 11, 11), caja_nota, border_radius=4)
    pygame.draw.rect(screen, (165, 92, 24), caja_nota, 1, border_radius=4)

    palabras_nota = info["nota"].split(" ")
    l1_nota, l2_nota = "", ""
    for p in palabras_nota:
        if len(l1_nota + " " + p) <= 64:
            l1_nota = (l1_nota + " " + p).strip()
        else:
            l2_nota = (l2_nota + " " + p).strip()

    if l2_nota:
        r_n1 = fuente_nota_ficha.render(l1_nota, True, (255, 226, 140))
        r_n2 = fuente_nota_ficha.render(l2_nota, True, (245, 214, 130))
        screen.blit(r_n1, r_n1.get_rect(center=(caja_nota.centerx, caja_nota.y + 12)))
        screen.blit(r_n2, r_n2.get_rect(center=(caja_nota.centerx, caja_nota.y + 26)))
    else:
        lbl_nota = fuente_nota_ficha.render(l1_nota, True, (255, 226, 140))
        screen.blit(lbl_nota, lbl_nota.get_rect(center=caja_nota.center))

    rect_cerrar_ficha = pygame.Rect(0, 0, 150, 38)
    rect_cerrar_ficha.center = (ficha_rect.centerx, ficha_rect.bottom - 36)
    hover_cerrar = rect_cerrar_ficha.collidepoint(mouse_pos)
    pygame.draw.rect(screen, (214, 142, 38) if hover_cerrar else (176, 108, 24), rect_cerrar_ficha, border_radius=6)
    pygame.draw.rect(screen, (255, 232, 138), rect_cerrar_ficha, 2, border_radius=6)
    lbl_cerrar = fuente_manual_txt.render("CERRAR (ESC)", True, (36, 18, 4))
    screen.blit(lbl_cerrar, lbl_cerrar.get_rect(center=rect_cerrar_ficha.center))


def draw_menu_principal():
    """Pantalla principal con botones: Iniciar Partida, Bodega y Capacitación."""
    draw_fondo_vivo_menu()
    mouse_pos = pygame.mouse.get_pos()

    cartel = crear_panel_cantina(700, 162)
    cartel_rect = cartel.get_rect(center=(WIDTH // 2, 148))
    screen.blit(cartel, cartel_rect)

    if logo_menu is not None:
        screen.blit(logo_menu, logo_menu.get_rect(midleft=(cartel_rect.left + 24, cartel_rect.centery)))
        centro_txt_x = cartel_rect.centerx + 62
    else:
        centro_txt_x = cartel_rect.centerx

    t1 = "JONATHAN"
    t2 = "HASTA LA ÚLTIMA COPA"
    s1 = fuente_titulo_menu.render(t1, True, (28, 10, 4))
    r1 = fuente_titulo_menu.render(t1, True, (255, 212, 96))
    screen.blit(s1, s1.get_rect(center=(centro_txt_x + 2, cartel_rect.top + 48)))
    screen.blit(r1, r1.get_rect(center=(centro_txt_x, cartel_rect.top + 46)))

    s2 = fuente_subtitulo_menu.render(t2, True, (28, 10, 4))
    r2 = fuente_subtitulo_menu.render(t2, True, (255, 240, 200))
    screen.blit(s2, s2.get_rect(center=(centro_txt_x + 2, cartel_rect.top + 88)))
    screen.blit(r2, r2.get_rect(center=(centro_txt_x, cartel_rect.top + 86)))

    sub = fuente_manual_desc.render("Mezcla, agita y descubre su reacción", True, (235, 195, 130))
    screen.blit(sub, sub.get_rect(center=(centro_txt_x, cartel_rect.top + 124)))

    dibujar_boton_placa(
        placa_jugar, rect_btn_jugar, "INICIAR PARTIDA",
        hover=rect_btn_jugar.collidepoint(mouse_pos)
    )
    dibujar_boton_placa(
        placa_bodega, rect_btn_bodega, "BODEGA DE LICORES",
        hover=rect_btn_bodega.collidepoint(mouse_pos)
    )
    dibujar_boton_placa(
        placa_manual, rect_btn_manual, "CAPACITACIÓN DE BARTENDER",
        hover=rect_btn_manual.collidepoint(mouse_pos)
    )

    pie = fuente_manual_desc.render(
        "[ENTER] Iniciar   |   [B] Bodega   |   [M] Capacitación   |   [ESPACIO] Música",
        True, (245, 225, 185)
    )
    screen.blit(pie, pie.get_rect(center=(WIDTH // 2, 476)))


def draw_menu_bodega():
    """Muestra las 16 botellas y adiciones de la cantina; al tocar una abre sus estadísticas."""
    global tarjetas_bodega_rects
    draw_fondo_vivo_menu()
    mouse_pos = pygame.mouse.get_pos()

    panel_rect = panel_bodega_bg.get_rect(center=(WIDTH // 2, 254))
    screen.blit(panel_bodega_bg, panel_rect)

    titulo = fuente_manual_titulo.render("BODEGA DE LA CANTINA", True, (255, 212, 96))
    sombra = fuente_manual_titulo.render("BODEGA DE LA CANTINA", True, (32, 12, 4))
    screen.blit(sombra, sombra.get_rect(center=(WIDTH // 2 + 2, panel_rect.top + 30)))
    screen.blit(titulo, titulo.get_rect(center=(WIDTH // 2, panel_rect.top + 28)))

    sub = fuente_manual_desc.render(
        "Haz clic sobre cualquier botella o adición para consultar sus estadísticas",
        True, (250, 236, 210)
    )
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, panel_rect.top + 54)))

    columnas = 4
    margen_x = panel_rect.left + 24
    inicio_y = panel_rect.top + 74
    ancho_celda = 214
    alto_celda = 90
    espacio_x = 8
    espacio_y = 6

    tarjetas_bodega_rects = []

    for idx, (img_botella, nombre_txt) in enumerate(miniaturas_bodega):
        nombre_clave = bottle_data[idx][0]
        fila = idx // columnas
        col = idx % columnas

        x = margen_x + col * (ancho_celda + espacio_x)
        y = inicio_y + fila * (alto_celda + espacio_y)
        tarjeta = pygame.Rect(x, y, ancho_celda, alto_celda)
        tarjetas_bodega_rects.append((tarjeta, nombre_clave))

        hover_card = (ingrediente_inspeccionado is None) and tarjeta.collidepoint(mouse_pos)
        color_fondo = (108, 20, 20) if hover_card else (78, 11, 11)
        color_borde = (255, 212, 96) if hover_card else (165, 92, 24)

        pygame.draw.rect(screen, color_fondo, tarjeta, border_radius=5)
        pygame.draw.rect(screen, color_borde, tarjeta, 2 if hover_card else 1, border_radius=5)

        nicho = pygame.Rect(x + 8, y + 8, 56, alto_celda - 16)
        pygame.draw.rect(screen, (42, 16, 10), nicho, border_radius=4)
        pygame.draw.rect(screen, (120, 66, 18), nicho, 1, border_radius=4)
        screen.blit(img_botella, img_botella.get_rect(center=nicho.center))

        palabras = nombre_txt.split(" ")
        if len(nombre_txt) > 13 and len(palabras) >= 2:
            l1 = " ".join(palabras[:-1])
            l2 = palabras[-1]
            r1 = fuente_manual_txt.render(l1, True, (255, 226, 140))
            r2 = fuente_manual_txt.render(l2, True, (248, 236, 214))
            screen.blit(r1, (nicho.right + 10, y + 20))
            screen.blit(r2, (nicho.right + 10, y + 39))
        else:
            r1 = fuente_manual_txt.render(nombre_txt, True, (255, 226, 140))
            screen.blit(r1, (nicho.right + 10, y + 28))

        hint = fuente_manual_desc.render("Ver stats", True, (215, 180, 120) if hover_card else (165, 130, 95))
        screen.blit(hint, (nicho.right + 10, y + 62))

    dibujar_boton_placa(
        placa_volver, rect_btn_volver, "VOLVER AL MENÚ",
        hover=(ingrediente_inspeccionado is None) and rect_btn_volver.collidepoint(mouse_pos)
    )

    if ingrediente_inspeccionado is not None:
        draw_ficha_ingrediente(ingrediente_inspeccionado, mouse_pos)


def draw_menu_manual():
    """Sección de Capacitación de Bartender integrada en el estilo de la cantina."""
    draw_fondo_vivo_menu()
    mouse_pos = pygame.mouse.get_pos()

    panel_rect = panel_manual_bg.get_rect(center=(WIDTH // 2, 255))
    screen.blit(panel_manual_bg, panel_rect)

    titulo = fuente_manual_titulo.render("CAPACITACIÓN DE BARTENDER", True, (255, 212, 96))
    sombra = fuente_manual_titulo.render("CAPACITACIÓN DE BARTENDER", True, (32, 12, 4))
    screen.blit(sombra, sombra.get_rect(center=(WIDTH // 2 + 2, panel_rect.top + 32)))
    screen.blit(titulo, titulo.get_rect(center=(WIDTH // 2, panel_rect.top + 30)))

    intro = fuente_manual_desc.render(
        "Combina licores y adiciones en la coctelera, bátelos en su punto y sírvelos a Jonathan.",
        True, (250, 236, 210)
    )
    screen.blit(intro, intro.get_rect(center=(WIDTH // 2, panel_rect.top + 58)))

    col_izq_x = panel_rect.left + 24
    col_der_x = panel_rect.centerx + 12
    top_contenido = panel_rect.top + 84

    hdr_ctrl = fuente_manual_sec.render("CONTROLES (TECLADO / RATÓN)", True, (255, 203, 104))
    screen.blit(hdr_ctrl, (col_izq_x, top_contenido))

    y_fila = top_contenido + 28
    for accion, clave, usa_raton, desc in MANUAL_CONTROLES:
        fila_rect = pygame.Rect(col_izq_x, y_fila - 2, 434, 44)
        pygame.draw.rect(screen, (84, 12, 12), fila_rect, border_radius=4)
        pygame.draw.rect(screen, (165, 92, 24), fila_rect, 1, border_radius=4)

        if clave == "flechas":
            k1, k2 = iconos_manual["flechas"]
            screen.blit(k1, (col_izq_x + 6, y_fila + 6))
            screen.blit(k2, (col_izq_x + 39, y_fila + 6))
            texto_x = col_izq_x + 78
        else:
            k_img = iconos_manual[clave]
            screen.blit(k_img, (col_izq_x + 6, y_fila + 6))
            texto_x = col_izq_x + k_img.get_width() + 10
            if usa_raton:
                screen.blit(iconos_manual["MOUSE"], (texto_x, y_fila + 6))
                texto_x += 26

        lbl_acc = fuente_manual_txt.render(accion, True, (255, 224, 130))
        lbl_desc = fuente_manual_desc.render(desc, True, (240, 226, 204))
        screen.blit(lbl_acc, (texto_x, y_fila + 3))
        screen.blit(lbl_desc, (texto_x, y_fila + 22))
        y_fila += 49

    hdr_pasos = fuente_manual_sec.render("PROTOCOLO DE SERVICIO", True, (255, 203, 104))
    screen.blit(hdr_pasos, (col_der_x, top_contenido))

    y_paso = top_contenido + 28
    for titulo_paso, detalle_paso in MANUAL_PASOS:
        caja = pygame.Rect(col_der_x, y_paso - 2, 432, 53)
        pygame.draw.rect(screen, (84, 12, 12), caja, border_radius=4)
        pygame.draw.rect(screen, (165, 92, 24), caja, 1, border_radius=4)

        screen.blit(fuente_manual_txt.render(titulo_paso, True, (255, 224, 130)), (col_der_x + 10, y_paso + 3))

        palabras = detalle_paso.split(" ")
        linea1, linea2 = "", ""
        for p in palabras:
            if len(linea1 + " " + p) <= 48:
                linea1 = (linea1 + " " + p).strip()
            else:
                linea2 = (linea2 + " " + p).strip()

        screen.blit(fuente_manual_desc.render(linea1, True, (248, 236, 214)), (col_der_x + 10, y_paso + 21))
        if linea2:
            screen.blit(fuente_manual_desc.render(linea2, True, (232, 214, 186)), (col_der_x + 10, y_paso + 36))
        y_paso += 59

    dibujar_boton_placa(
        placa_volver, rect_btn_volver, "VOLVER AL MENÚ",
        hover=rect_btn_volver.collidepoint(mouse_pos)
    )


# =====================================
# BUCLE PRINCIPAL
# =====================================
primera_bebida = cola_bebidas.frente


def run():
    global cancion_pendiente, ingrediente_inspeccionado
    reproducir_siguiente()
    running = True
    estado = "MENU"  # Estados: "MENU", "BODEGA", "MANUAL", "JUEGO"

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
                    alternar_musica()

                elif estado == "MENU":
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        estado = "JUEGO"
                    elif event.key == pygame.K_b:
                        ingrediente_inspeccionado = None
                        estado = "BODEGA"
                    elif event.key == pygame.K_m:
                        estado = "MANUAL"
                    elif event.key == pygame.K_ESCAPE:
                        running = False

                elif estado == "BODEGA":
                    if ingrediente_inspeccionado is not None:
                        if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE):
                            ingrediente_inspeccionado = None
                    elif event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE, pygame.K_b):
                        estado = "MENU"

                elif estado == "MANUAL":
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE, pygame.K_m):
                        estado = "MENU"

                elif estado == "JUEGO":
                    if event.key == pygame.K_ESCAPE:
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

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if estado == "MENU":
                    if rect_btn_jugar.collidepoint(event.pos):
                        estado = "JUEGO"
                    elif rect_btn_bodega.collidepoint(event.pos):
                        ingrediente_inspeccionado = None
                        estado = "BODEGA"
                    elif rect_btn_manual.collidepoint(event.pos):
                        estado = "MANUAL"

                elif estado == "BODEGA":
                    if ingrediente_inspeccionado is not None:
                        ficha_zona = pygame.Rect(WIDTH // 2 - 270, HEIGHT // 2 - 215, 540, 410)
                        if rect_cerrar_ficha.collidepoint(event.pos) or not ficha_zona.collidepoint(event.pos):
                            ingrediente_inspeccionado = None
                    else:
                        if rect_btn_volver.collidepoint(event.pos):
                            estado = "MENU"
                        else:
                            for rect_card, clave_ing in tarjetas_bodega_rects:
                                if rect_card.collidepoint(event.pos):
                                    ingrediente_inspeccionado = clave_ing
                                    break

                elif estado == "MANUAL":
                    if rect_btn_volver.collidepoint(event.pos):
                        estado = "MENU"

                elif estado == "JUEGO":
                    for nombre, boton in botones.items():
                        if boton.collidepoint(event.pos):
                            if ejecutar_accion(nombre) and nombre == "batir":
                                fuentes_batido.add("raton")
                            break

            elif event.type == pygame.KEYUP and event.key == pygame.K_x:
                fuentes_batido.discard("teclado")

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                fuentes_batido.discard("raton")

            elif event.type == pygame.WINDOWFOCUSLOST:
                fuentes_batido.clear()

        if estado == "MENU":
            draw_menu_principal()
        elif estado == "BODEGA":
            draw_menu_bodega()
        elif estado == "MANUAL":
            draw_menu_manual()
        else:
            actualizar_animacion()
            actualizar_batido()
            actualizar_servir()
            draw_scene()

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    run()
# =====================================
# MENU VERS PREV
# =====================================
# NOMBRES_BEBIDAS = {
#     "SmirnoffTamarindo": "Smirnoff Tamarindo",
#     "Cachaza": "Cachaza",
#     "buchana": "Buchanan's",
#     "BlueLabel": "Blue Label",
#     "Baileys": "Baileys",
#     "Bacardi": "Ron Bacardí",
#     "amarillon": "Aguardiente Amarillo",
#     "Ron": "Ron Viejo",
#     "Poker": "Cerveza Poker",
#     "Nectar": "Aguardiente Néctar",
#     "FourLoko": "Four Loko",
#     "lambrusco": "Vino Lambrusco",
#     "CocaCola": "Coca-Cola",
#     "cariñoso": "Vino Cariñoso",
#     "Limones": "Limones",
#     "TasaHielo": "Taza de Hielo",
# }

# placa_jugar = crear_placa_pixelart(340, 54)
# placa_bodega = crear_placa_pixelart(340, 54)
# placa_manual = crear_placa_pixelart(340, 54)
# placa_volver = crear_placa_pixelart(250, 50)
# panel_bodega_bg = crear_panel_cantina(930, 470)

# rect_btn_jugar = placa_jugar.get_rect(center=(WIDTH // 2, 292))
# rect_btn_bodega = placa_bodega.get_rect(center=(WIDTH // 2, 356))
# rect_btn_manual = placa_manual.get_rect(center=(WIDTH // 2, 420))
# rect_btn_volver = placa_volver.get_rect(center=(WIDTH // 2, 506))

# # Precalcular miniaturas uniformes de las 16 botellas/adiciones para la Bodega
# miniaturas_bodega = []
# for idx, (nombre_clave, _, _, _, _) in enumerate(bottle_data):
#     img_orig = bottle_images[idx]
#     w_o, h_o = img_orig.get_size()
#     factor = min(46 / max(1, w_o), 58 / max(1, h_o))
#     mini = pygame.transform.smoothscale(
#         img_orig, (max(1, int(w_o * factor)), max(1, int(h_o * factor)))
#     )
#     nombre_mostrar = NOMBRES_BEBIDAS.get(nombre_clave, nombre_clave)
#     miniaturas_bodega.append((mini, nombre_mostrar))

# # Variables de control para la ficha de estadísticas al tocar una botella
# ingrediente_inspeccionado = None  # Clave interna del ingrediente seleccionado (ej. "Ron")
# tarjetas_bodega_rects = []        # Lista de tuplas (pygame.Rect, nombre_clave)
# rect_cerrar_ficha = pygame.Rect(0, 0, 150, 38)


# def obtener_stats_dinamicas(nombre_clave):
#     """Lee en tiempo real los atributos desde data/ingredientes.py y game.py."""
#     datos_raw = ingredientes.get(nombre_clave, {})
#     color_liquido = datos_raw.get("Color", (244, 186, 68))

#     atributos = []
#     for k, v in datos_raw.items():
#         if k == "Color":
#             continue
#         atributos.append((str(k), v))

#     if nombre_clave == "TasaHielo":
#         nota_extra = "Adición fresca: enfría la mezcla sin alterar alcohol."
#     else:
#         try:
#             props = calcular_propiedades([nombre_clave])
#             puntaje_solo = round(calcular_puntuacion([nombre_clave], props), 2)
#             nota_extra = f"Puntuación base individual: {puntaje_solo} pts"
#         except Exception:
#             nota_extra = "Ingrediente especial de la cantina."

#     return {
#         "nombre": NOMBRES_BEBIDAS.get(nombre_clave, nombre_clave),
#         "clave": nombre_clave,
#         "color": color_liquido,
#         "atributos": atributos,
#         "nota": nota_extra,
#     }


# def draw_ficha_ingrediente(nombre_clave, mouse_pos):
#     """Dibuja la ficha emergente con las estadísticas actualizadas del ingrediente tocado."""
#     global rect_cerrar_ficha

#     velo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
#     velo.fill((10, 6, 4, 175))
#     screen.blit(velo, (0, 0))

#     ficha = crear_panel_cantina(520, 360)
#     ficha_rect = ficha.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 10))
#     screen.blit(ficha, ficha_rect)

#     info = obtener_stats_dinamicas(nombre_clave)

#     idx = bottle_indices.get(nombre_clave, 0)
#     img_botella = bottle_images[idx]
#     w_o, h_o = img_botella.get_size()
#     factor = min(74 / max(1, w_o), 105 / max(1, h_o))
#     sprite_grande = pygame.transform.smoothscale(
#         img_botella, (max(1, int(w_o * factor)), max(1, int(h_o * factor)))
#     )

#     vitrina = pygame.Rect(ficha_rect.left + 26, ficha_rect.top + 56, 125, 165)
#     pygame.draw.rect(screen, (42, 16, 10), vitrina, border_radius=6)
#     pygame.draw.rect(screen, (242, 184, 84), vitrina, 2, border_radius=6)
#     screen.blit(sprite_grande, sprite_grande.get_rect(center=(vitrina.centerx, vitrina.centery - 12)))

#     muestra_color = pygame.Rect(vitrina.left + 14, vitrina.bottom - 26, vitrina.width - 28, 14)
#     pygame.draw.rect(screen, info["color"], muestra_color, border_radius=3)
#     pygame.draw.rect(screen, (25, 12, 5), muestra_color, 1, border_radius=3)

#     lbl_titulo = fuente_manual_sec.render(info["nombre"].upper(), True, (255, 212, 96))
#     screen.blit(lbl_titulo, lbl_titulo.get_rect(center=(ficha_rect.centerx, ficha_rect.top + 30)))

#     stats_x = vitrina.right + 20
#     stats_y = ficha_rect.top + 58
#     ancho_barra_max = ficha_rect.right - stats_x - 28

#     if not info["atributos"]:
#         lbl_vacio = fuente_manual_desc.render("Sin estadísticas numéricas registradas.", True, (240, 226, 204))
#         screen.blit(lbl_vacio, (stats_x, stats_y))
#     else:
#         for attr_nombre, attr_val in info["atributos"]:
#             txt_stat = f"{attr_nombre}: {attr_val}"
#             lbl_stat = fuente_manual_txt.render(txt_stat, True, (252, 238, 214))
#             screen.blit(lbl_stat, (stats_x, stats_y))

#             if isinstance(attr_val, (int, float)):
#                 barra_bg = pygame.Rect(stats_x, stats_y + 20, ancho_barra_max, 10)
#                 pygame.draw.rect(screen, (46, 14, 12), barra_bg, border_radius=3)
#                 pygame.draw.rect(screen, (165, 92, 24), barra_bg, 1, border_radius=3)

#                 escala_max = 100.0 if abs(attr_val) > 10 else 10.0
#                 proporcion = max(0.0, min(1.0, abs(float(attr_val)) / escala_max))
#                 ancho_fill = int((ancho_barra_max - 2) * proporcion)
#                 if ancho_fill > 0:
#                     color_barra = (222, 95, 85) if attr_val < 0 else (244, 186, 68)
#                     pygame.draw.rect(
#                         screen, color_barra,
#                         (barra_bg.x + 1, barra_bg.y + 1, ancho_fill, barra_bg.height - 2),
#                         border_radius=2
#                     )
#                 stats_y += 38
#             else:
#                 stats_y += 26

#     caja_nota = pygame.Rect(ficha_rect.left + 26, ficha_rect.bottom - 102, ficha_rect.width - 52, 34)
#     pygame.draw.rect(screen, (78, 11, 11), caja_nota, border_radius=4)
#     pygame.draw.rect(screen, (165, 92, 24), caja_nota, 1, border_radius=4)
#     lbl_nota = fuente_manual_desc.render(info["nota"], True, (255, 226, 140))
#     screen.blit(lbl_nota, lbl_nota.get_rect(center=caja_nota.center))

#     rect_cerrar_ficha = pygame.Rect(0, 0, 150, 38)
#     rect_cerrar_ficha.center = (ficha_rect.centerx, ficha_rect.bottom - 38)
#     hover_cerrar = rect_cerrar_ficha.collidepoint(mouse_pos)
#     pygame.draw.rect(screen, (214, 142, 38) if hover_cerrar else (176, 108, 24), rect_cerrar_ficha, border_radius=6)
#     pygame.draw.rect(screen, (255, 232, 138), rect_cerrar_ficha, 2, border_radius=6)
#     lbl_cerrar = fuente_manual_txt.render("CERRAR (ESC)", True, (36, 18, 4))
#     screen.blit(lbl_cerrar, lbl_cerrar.get_rect(center=rect_cerrar_ficha.center))


# def draw_menu_principal():
#     """Pantalla principal con botones: Iniciar Partida, Bodega y Capacitación."""
#     draw_fondo_vivo_menu()
#     mouse_pos = pygame.mouse.get_pos()

#     cartel = crear_panel_cantina(700, 162)
#     cartel_rect = cartel.get_rect(center=(WIDTH // 2, 148))
#     screen.blit(cartel, cartel_rect)

#     if logo_menu is not None:
#         screen.blit(logo_menu, logo_menu.get_rect(midleft=(cartel_rect.left + 24, cartel_rect.centery)))
#         centro_txt_x = cartel_rect.centerx + 62
#     else:
#         centro_txt_x = cartel_rect.centerx

#     t1 = "JONATHAN"
#     t2 = "HASTA LA ÚLTIMA COPA"
#     s1 = fuente_titulo_menu.render(t1, True, (28, 10, 4))
#     r1 = fuente_titulo_menu.render(t1, True, (255, 212, 96))
#     screen.blit(s1, s1.get_rect(center=(centro_txt_x + 2, cartel_rect.top + 48)))
#     screen.blit(r1, r1.get_rect(center=(centro_txt_x, cartel_rect.top + 46)))

#     s2 = fuente_subtitulo_menu.render(t2, True, (28, 10, 4))
#     r2 = fuente_subtitulo_menu.render(t2, True, (255, 240, 200))
#     screen.blit(s2, s2.get_rect(center=(centro_txt_x + 2, cartel_rect.top + 88)))
#     screen.blit(r2, r2.get_rect(center=(centro_txt_x, cartel_rect.top + 86)))

#     sub = fuente_manual_desc.render("Mezcla, agita y descubre su reacción", True, (235, 195, 130))
#     screen.blit(sub, sub.get_rect(center=(centro_txt_x, cartel_rect.top + 124)))

#     dibujar_boton_placa(
#         placa_jugar, rect_btn_jugar, "INICIAR PARTIDA",
#         hover=rect_btn_jugar.collidepoint(mouse_pos)
#     )
#     dibujar_boton_placa(
#         placa_bodega, rect_btn_bodega, "BODEGA DE LICORES",
#         hover=rect_btn_bodega.collidepoint(mouse_pos)
#     )
#     dibujar_boton_placa(
#         placa_manual, rect_btn_manual, "CAPACITACIÓN DE BARTENDER",
#         hover=rect_btn_manual.collidepoint(mouse_pos)
#     )

#     pie = fuente_manual_desc.render(
#         "[ENTER] Iniciar   |   [B] Bodega   |   [M] Capacitación   |   [ESPACIO] Música",
#         True, (245, 225, 185)
#     )
#     screen.blit(pie, pie.get_rect(center=(WIDTH // 2, 476)))


# def draw_menu_bodega():
#     """Muestra las 16 botellas y adiciones de la cantina; al tocar una abre sus estadísticas."""
#     global tarjetas_bodega_rects
#     draw_fondo_vivo_menu()
#     mouse_pos = pygame.mouse.get_pos()

#     panel_rect = panel_bodega_bg.get_rect(center=(WIDTH // 2, 254))
#     screen.blit(panel_bodega_bg, panel_rect)

#     titulo = fuente_manual_titulo.render("BODEGA DE LA CANTINA", True, (255, 212, 96))
#     sombra = fuente_manual_titulo.render("BODEGA DE LA CANTINA", True, (32, 12, 4))
#     screen.blit(sombra, sombra.get_rect(center=(WIDTH // 2 + 2, panel_rect.top + 30)))
#     screen.blit(titulo, titulo.get_rect(center=(WIDTH // 2, panel_rect.top + 28)))

#     sub = fuente_manual_desc.render(
#         "Haz clic sobre cualquier botella o adición para consultar sus estadísticas",
#         True, (250, 236, 210)
#     )
#     screen.blit(sub, sub.get_rect(center=(WIDTH // 2, panel_rect.top + 54)))

#     columnas = 4
#     margen_x = panel_rect.left + 24
#     inicio_y = panel_rect.top + 74
#     ancho_celda = 214
#     alto_celda = 90
#     espacio_x = 8
#     espacio_y = 6

#     tarjetas_bodega_rects = []

#     for idx, (img_botella, nombre_txt) in enumerate(miniaturas_bodega):
#         nombre_clave = bottle_data[idx][0]
#         fila = idx // columnas
#         col = idx % columnas

#         x = margen_x + col * (ancho_celda + espacio_x)
#         y = inicio_y + fila * (alto_celda + espacio_y)
#         tarjeta = pygame.Rect(x, y, ancho_celda, alto_celda)
#         tarjetas_bodega_rects.append((tarjeta, nombre_clave))

#         hover_card = (ingrediente_inspeccionado is None) and tarjeta.collidepoint(mouse_pos)
#         color_fondo = (108, 20, 20) if hover_card else (78, 11, 11)
#         color_borde = (255, 212, 96) if hover_card else (165, 92, 24)

#         pygame.draw.rect(screen, color_fondo, tarjeta, border_radius=5)
#         pygame.draw.rect(screen, color_borde, tarjeta, 2 if hover_card else 1, border_radius=5)

#         nicho = pygame.Rect(x + 8, y + 8, 56, alto_celda - 16)
#         pygame.draw.rect(screen, (42, 16, 10), nicho, border_radius=4)
#         pygame.draw.rect(screen, (120, 66, 18), nicho, 1, border_radius=4)
#         screen.blit(img_botella, img_botella.get_rect(center=nicho.center))

#         palabras = nombre_txt.split(" ")
#         if len(nombre_txt) > 13 and len(palabras) >= 2:
#             l1 = " ".join(palabras[:-1])
#             l2 = palabras[-1]
#             r1 = fuente_manual_txt.render(l1, True, (255, 226, 140))
#             r2 = fuente_manual_txt.render(l2, True, (248, 236, 214))
#             screen.blit(r1, (nicho.right + 10, y + 20))
#             screen.blit(r2, (nicho.right + 10, y + 39))
#         else:
#             r1 = fuente_manual_txt.render(nombre_txt, True, (255, 226, 140))
#             screen.blit(r1, (nicho.right + 10, y + 28))

#         hint = fuente_manual_desc.render("Ver stats", True, (215, 180, 120) if hover_card else (165, 130, 95))
#         screen.blit(hint, (nicho.right + 10, y + 62))

#     dibujar_boton_placa(
#         placa_volver, rect_btn_volver, "VOLVER AL MENÚ",
#         hover=(ingrediente_inspeccionado is None) and rect_btn_volver.collidepoint(mouse_pos)
#     )

#     if ingrediente_inspeccionado is not None:
#         draw_ficha_ingrediente(ingrediente_inspeccionado, mouse_pos)


# def draw_menu_manual():
#     """Sección de Capacitación de Bartender integrada en el estilo de la cantina."""
#     draw_fondo_vivo_menu()
#     mouse_pos = pygame.mouse.get_pos()

#     panel_rect = panel_manual_bg.get_rect(center=(WIDTH // 2, 255))
#     screen.blit(panel_manual_bg, panel_rect)

#     titulo = fuente_manual_titulo.render("CAPACITACIÓN DE BARTENDER", True, (255, 212, 96))
#     sombra = fuente_manual_titulo.render("CAPACITACIÓN DE BARTENDER", True, (32, 12, 4))
#     screen.blit(sombra, sombra.get_rect(center=(WIDTH // 2 + 2, panel_rect.top + 32)))
#     screen.blit(titulo, titulo.get_rect(center=(WIDTH // 2, panel_rect.top + 30)))

#     intro = fuente_manual_desc.render(
#         "Combina licores y adiciones en la coctelera, bátelos en su punto y sírvelos a Jonathan.",
#         True, (250, 236, 210)
#     )
#     screen.blit(intro, intro.get_rect(center=(WIDTH // 2, panel_rect.top + 58)))

#     col_izq_x = panel_rect.left + 24
#     col_der_x = panel_rect.centerx + 12
#     top_contenido = panel_rect.top + 84

#     hdr_ctrl = fuente_manual_sec.render("CONTROLES (TECLADO / RATÓN)", True, (255, 203, 104))
#     screen.blit(hdr_ctrl, (col_izq_x, top_contenido))

#     y_fila = top_contenido + 28
#     for accion, clave, usa_raton, desc in MANUAL_CONTROLES:
#         fila_rect = pygame.Rect(col_izq_x, y_fila - 2, 434, 44)
#         pygame.draw.rect(screen, (84, 12, 12), fila_rect, border_radius=4)
#         pygame.draw.rect(screen, (165, 92, 24), fila_rect, 1, border_radius=4)

#         if clave == "flechas":
#             k1, k2 = iconos_manual["flechas"]
#             screen.blit(k1, (col_izq_x + 6, y_fila + 6))
#             screen.blit(k2, (col_izq_x + 39, y_fila + 6))
#             texto_x = col_izq_x + 78
#         else:
#             k_img = iconos_manual[clave]
#             screen.blit(k_img, (col_izq_x + 6, y_fila + 6))
#             texto_x = col_izq_x + k_img.get_width() + 10
#             if usa_raton:
#                 screen.blit(iconos_manual["MOUSE"], (texto_x, y_fila + 6))
#                 texto_x += 26

#         lbl_acc = fuente_manual_txt.render(accion, True, (255, 224, 130))
#         lbl_desc = fuente_manual_desc.render(desc, True, (240, 226, 204))
#         screen.blit(lbl_acc, (texto_x, y_fila + 3))
#         screen.blit(lbl_desc, (texto_x, y_fila + 22))
#         y_fila += 49

#     hdr_pasos = fuente_manual_sec.render("PROTOCOLO DE SERVICIO", True, (255, 203, 104))
#     screen.blit(hdr_pasos, (col_der_x, top_contenido))

#     y_paso = top_contenido + 28
#     for titulo_paso, detalle_paso in MANUAL_PASOS:
#         caja = pygame.Rect(col_der_x, y_paso - 2, 432, 53)
#         pygame.draw.rect(screen, (84, 12, 12), caja, border_radius=4)
#         pygame.draw.rect(screen, (165, 92, 24), caja, 1, border_radius=4)

#         screen.blit(fuente_manual_txt.render(titulo_paso, True, (255, 224, 130)), (col_der_x + 10, y_paso + 3))

#         palabras = detalle_paso.split(" ")
#         linea1, linea2 = "", ""
#         for p in palabras:
#             if len(linea1 + " " + p) <= 48:
#                 linea1 = (linea1 + " " + p).strip()
#             else:
#                 linea2 = (linea2 + " " + p).strip()

#         screen.blit(fuente_manual_desc.render(linea1, True, (248, 236, 214)), (col_der_x + 10, y_paso + 21))
#         if linea2:
#             screen.blit(fuente_manual_desc.render(linea2, True, (232, 214, 186)), (col_der_x + 10, y_paso + 36))
#         y_paso += 59

#     dibujar_boton_placa(
#         placa_volver, rect_btn_volver, "VOLVER AL MENÚ",
#         hover=rect_btn_volver.collidepoint(mouse_pos)
#     )


# # =====================================
# # BUCLE PRINCIPAL
# # =====================================
# primera_bebida = cola_bebidas.frente


# def run():
#     global cancion_pendiente, ingrediente_inspeccionado
#     reproducir_siguiente()
#     running = True
#     estado = "MENU"  # Estados: "MENU", "BODEGA", "MANUAL", "JUEGO"

#     while running:
#         for event in pygame.event.get():
#             if event.type == pygame.QUIT:
#                 running = False

#             elif event.type == MUSIC_END:
#                 if musica_pausada:
#                     cancion_pendiente = True
#                 else:
#                     reproducir_siguiente()

#             elif event.type == pygame.KEYDOWN and not getattr(event, "repeat", 0):
#                 if event.key == pygame.K_SPACE:
#                     alternar_musica()

#                 elif estado == "MENU":
#                     if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
#                         estado = "JUEGO"
#                     elif event.key == pygame.K_b:
#                         ingrediente_inspeccionado = None
#                         estado = "BODEGA"
#                     elif event.key == pygame.K_m:
#                         estado = "MANUAL"
#                     elif event.key == pygame.K_ESCAPE:
#                         running = False

#                 elif estado == "BODEGA":
#                     if ingrediente_inspeccionado is not None:
#                         if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE):
#                             ingrediente_inspeccionado = None
#                     elif event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE, pygame.K_b):
#                         estado = "MENU"

#                 elif estado == "MANUAL":
#                     if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE, pygame.K_m):
#                         estado = "MENU"

#                 elif estado == "JUEGO":
#                     if event.key == pygame.K_ESCAPE:
#                         reiniciar_turno()
#                     elif event.key == pygame.K_z:
#                         ejecutar_accion("echar")
#                     elif event.key == pygame.K_x:
#                         if ejecutar_accion("batir"):
#                             fuentes_batido.add("teclado")
#                     elif event.key == pygame.K_c:
#                         ejecutar_accion("servir")
#                     elif controles_libres():
#                         if event.key == pygame.K_RIGHT:
#                             cola_bebidas.siguiente()
#                         elif event.key == pygame.K_LEFT:
#                             cola_bebidas.anterior()

#             elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
#                 if estado == "MENU":
#                     if rect_btn_jugar.collidepoint(event.pos):
#                         estado = "JUEGO"
#                     elif rect_btn_bodega.collidepoint(event.pos):
#                         ingrediente_inspeccionado = None
#                         estado = "BODEGA"
#                     elif rect_btn_manual.collidepoint(event.pos):
#                         estado = "MANUAL"

#                 elif estado == "BODEGA":
#                     if ingrediente_inspeccionado is not None:
#                         ficha_zona = pygame.Rect(WIDTH // 2 - 260, HEIGHT // 2 - 190, 520, 360)
#                         if rect_cerrar_ficha.collidepoint(event.pos) or not ficha_zona.collidepoint(event.pos):
#                             ingrediente_inspeccionado = None
#                     else:
#                         if rect_btn_volver.collidepoint(event.pos):
#                             estado = "MENU"
#                         else:
#                             for rect_card, clave_ing in tarjetas_bodega_rects:
#                                 if rect_card.collidepoint(event.pos):
#                                     ingrediente_inspeccionado = clave_ing
#                                     break

#                 elif estado == "MANUAL":
#                     if rect_btn_volver.collidepoint(event.pos):
#                         estado = "MENU"

#                 elif estado == "JUEGO":
#                     for nombre, boton in botones.items():
#                         if boton.collidepoint(event.pos):
#                             if ejecutar_accion(nombre) and nombre == "batir":
#                                 fuentes_batido.add("raton")
#                             break

#             elif event.type == pygame.KEYUP and event.key == pygame.K_x:
#                 fuentes_batido.discard("teclado")

#             elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
#                 fuentes_batido.discard("raton")

#             elif event.type == pygame.WINDOWFOCUSLOST:
#                 fuentes_batido.clear()

#         if estado == "MENU":
#             draw_menu_principal()
#         elif estado == "BODEGA":
#             draw_menu_bodega()
#         elif estado == "MANUAL":
#             draw_menu_manual()
#         else:
#             actualizar_animacion()
#             actualizar_batido()
#             actualizar_servir()
#             draw_scene()

#         pygame.display.flip()
#         clock.tick(60)

#     pygame.quit()


# if __name__ == "__main__":
#     run()