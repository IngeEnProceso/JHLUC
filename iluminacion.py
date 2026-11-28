"""Iluminación adicional aditiva; el fondo original es la luz ambiental permanente."""
import json
import math
from pathlib import Path
import pygame


class RitmoMusical:
    def __init__(self, ruta):
        data = json.loads(Path(ruta).read_text(encoding='utf-8'))
        self.paso = data['step_ms']
        self.pistas = data['tracks']
        self.pista = []
        self.inicio = 0
        self.pausa = None

    def empezar(self, nombre, ahora):
        self.pista = self.pistas.get(nombre, [])
        self.inicio = ahora
        self.pausa = None

    def pausar(self, ahora):
        if self.pausa is None:
            self.pausa = ahora

    def reanudar(self, ahora):
        if self.pausa is not None:
            self.inicio += ahora - self.pausa
            self.pausa = None

    def pulso(self, ahora, activo):
        if not activo or self.pausa is not None or not self.pista:
            return 0.0
        pos = max(0, (ahora - self.inicio) / self.paso)
        i = int(pos)
        if i >= len(self.pista):
            return 0.0
        j = min(i + 1, len(self.pista) - 1)
        return (self.pista[i] + (self.pista[j] - self.pista[i]) * (pos-i)) / 255


class LucesBar:
    def __init__(self):
        # Halos locales suaves con base negra: BLEND_RGB_ADD solo añade luz.
        self.halos = []
        for centro, radio, color in [((147,69),(82,78),(34,17,4)), ((849,69),(82,78),(34,17,4)),
                                      ((430,190),(290,125),(16,9,3)), ((480,390),(380,60),(24,13,4)),
                                      ((125,350),(78,63),(8,13,23))]:
            rx,ry=radio; halo=pygame.Surface((rx*2,ry*2))
            for y in range(ry*2):
                for x in range(rx*2):
                    r=((x-rx)/rx)**2+((y-ry)/ry)**2
                    if r<1:
                        halo.set_at((x,y),tuple(round(c*(1-r)**2) for c in color))
            self.halos.append((halo,(centro[0]-rx,centro[1]-ry)))

    def dibujar(self, screen, activo, pulso):
        if not activo:
            return  # sin máscaras oscuras, sin apagar los faroles del PNG
        factor = .23 + .77 * pulso
        clip=screen.get_clip()
        screen.set_clip(pygame.Rect(0,0,screen.get_width(),455))
        try:
            for base,pos in self.halos:
                halo=base.copy(); v=round(255*factor)
                halo.fill((v,v,v),special_flags=pygame.BLEND_RGB_MULT)
                screen.blit(halo,pos,special_flags=pygame.BLEND_RGB_ADD)
        finally:
            screen.set_clip(clip)
