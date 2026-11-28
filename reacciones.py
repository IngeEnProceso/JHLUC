"""Animación por transformaciones de PNG personalizados. Ningún miembro u ojo se dibuja por código."""
import json
import math
import random
import warnings
import pygame
from config_visual import (CHARACTER_X, CHARACTER_Y, CHARACTER_SCALE, BAR_Y,
    MOUTH_OFFSET_X, MOUTH_OFFSET_Y, FIRE_SHIFT_X, FLIGHT_SCALE, SMOOTH_SPRITES)
from logica_reacciones import ETIQUETAS

DURACIONES = {'rayo': 4600, 'fantasma': 6100, 'explosion': 5300, 'fuego': 4900,
              'congelado': 4700, 'vomito': 5000, 'desmayo': 4200, 'gusto': 3900, 'celestial': 6500}

def clamp(t): return max(0., min(1., t))
def ease(t):
    t = clamp(t)
    return t*t*(3-2*t)

def fade_color(im, color, amount, desaturate=False):
    """Tintar solo píxeles existentes, sin alterar el alfa del PNG."""
    grayscale = getattr(pygame.transform, "grayscale", None)
    result = grayscale(im) if desaturate and grayscale else im.copy()
    # RGB only; la transparencia de la imagen se conserva.
    result.fill(tuple(round(255*(1-amount)+c*amount) for c in color), special_flags=pygame.BLEND_RGB_MULT)
    result.fill(tuple(round(c*amount*.28) for c in color), special_flags=pygame.BLEND_RGB_ADD)
    return result

class BancoReacciones:
    """Precarga imágenes y metadatos; cada variante usa su propio ancla de cintura."""
    def __init__(self, ruta, fallback=None, manifest=None):
        self.ruta = ruta
        try:
            self.config = json.loads((manifest or ruta/'sprites.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.config = {}
        self.sprites = {}
        self.meta = {}
        for name in ('cuerpo','like','tiznado','celestial','fuego','hielo','rayo','vomito_1','vomito_2','vomito_3','vomito_4'):
            m = self.config.get(name, {})
            try:
                src = pygame.image.load(str(ruta / m.get('file', f'jonathan_{name}.png'))).convert_alpha()
                k = CHARACTER_SCALE * float(m.get('factor', 1))
                w,h = src.get_size()
                size = (max(1, round(w*k)), max(1, round(h*k)))
                scale = pygame.transform.smoothscale if SMOOTH_SPRITES else pygame.transform.scale
                self.sprites[name] = scale(src,size)
                ax,ay = m.get('anchor',(w/2,h/2))
                mx,my = m.get('mouth',(w/2,h*.2))
                self.meta[name] = (ax*k,ay*k,mx*k,my*k)
            except (OSError, pygame.error, TypeError, ValueError) as exc:
                warnings.warn(f'Sprite {name} no disponible: {exc}; se usará la pose base.')
        if 'cuerpo' not in self.sprites:
            self.sprites['cuerpo'] = fallback if fallback is not None else pygame.Surface((1,1),pygame.SRCALPHA)
            w,h = self.sprites['cuerpo'].get_size()
            self.meta['cuerpo'] = (w/2,h,w/2,h*.24)
        for name in ('like','tiznado','celestial','fuego','hielo','rayo','vomito_1','vomito_2','vomito_3','vomito_4'):
            if name not in self.sprites:
                self.sprites[name] = self.sprites['cuerpo']
                self.meta[name] = self.meta['cuerpo']
        self.ghost = fade_color(self.sprites['cuerpo'], (160,238,255), .65, desaturate=True)
        self.ghost.set_alpha(166)
        self.pale = fade_color(self.sprites['cuerpo'], (210,232,242), .55, desaturate=True)
        self.sick = fade_color(self.sprites['cuerpo'], (130,245,95), .37)
        self.vomit_frames = ('vomito_1','vomito_2','vomito_3','vomito_4')

    def pose(self, name='cuerpo', x=CHARACTER_X, y=CHARACTER_Y, sx=1., sy=1., angle=0., image=None, alpha=255):
        image = self.sprites[name] if image is None else image
        ax,ay,mx,my = self.meta[name]
        if sx != 1 or sy != 1:
            image = pygame.transform.scale(image,(max(1,round(image.get_width()*sx)),max(1,round(image.get_height()*sy))))
        ax*=sx; ay*=sy; mx*=sx; my*=sy
        if angle:
            # Rotar alrededor del ancla, conservando coordenadas de la boca.
            cx,cy=image.get_width()/2,image.get_height()/2
            c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
            image=pygame.transform.rotate(image,angle)
            def rotate_point(px,py):
                dx,dy=px-cx,py-cy
                return image.get_width()/2 + c*dx+s*dy, image.get_height()/2-s*dx+c*dy
            ax,ay=rotate_point(ax,ay); mx,my=rotate_point(mx,my)
        if alpha != 255:
            image=image.copy(); image.set_alpha(alpha)
        pos=(round(x-ax),round(y-ay)); mouth=(pos[0]+mx,pos[1]+my)
        return image,pos,mouth

    def draw_idle(self, screen, now, serving=0):
        breathe=1+.005*math.sin(now/360)
        # Durante el servicio se inclina el PNG entero, sin dibujar manos.
        angle= -3*math.sin(math.pi*serving) if serving else 0
        im,pos,mouth=self.pose(sy=breathe,angle=angle)
        screen.blit(im,pos)
        return mouth

class ReaccionVisual:
    def __init__(self,tipo,inicio,banco):
        self.tipo=tipo; self.inicio=inicio; self.banco=banco
        self.duracion=DURACIONES[tipo]
        rng=random.Random(2026+list(DURACIONES).index(tipo))
        self.seeds=[(rng.random(),rng.random(),rng.random(),rng.random()) for _ in range(100)]
        self.mouth=(CHARACTER_X,CHARACTER_Y-184)

    @property
    def etiqueta(self): return ETIQUETAS[self.tipo]
    def elapsed(self,now): return max(0,now-self.inicio)
    def terminada(self,now): return self.elapsed(now)>=self.duracion
    def destruido(self,now): return self.tipo=='explosion' and self.elapsed(now)>=815
    def vibracion(self,now):
        t=self.elapsed(now); windows={'explosion':(740,1900,13),'rayo':(550,2200,7),
             'fuego':(850,2750,4),'congelado':(0,550,3),'desmayo':(2200,2520,5)}
        lo,hi,a=windows.get(self.tipo,(0,0,0))
        if not lo<=t<hi:return (0,0)
        amp=a*(1-.65*(t-lo)/(hi-lo))
        return round(amp*math.sin(t*.085)), round(amp*math.cos(t*.117))

    def _draw(self,dest,name='cuerpo',**kwargs):
        im,pos,mouth=self.banco.pose(name,**kwargs); dest.blit(im,pos); self.mouth=mouth

    def dibujar(self,destino,sprite_original,rect,ahora):
        t=self.elapsed(ahora); k=self.tipo; x=CHARACTER_X; y=CHARACTER_Y
        # El mostrador se dibuja posteriormente, no se corta el sprite original.
        if k=='celestial':
            if t<650: self._draw(destino); return
            u=clamp((t-650)/5000)
            rise=1000*u**1.65
            perspective=1-(1-FLIGHT_SCALE)*ease(u/.36)
            self._draw(destino,'celestial',x=x+4*math.sin(t/300),y=y-rise,sx=perspective,sy=perspective)
        elif k=='fantasma':
            self._draw(destino,image=self.banco.pale if t>=500 else None)
            if t>=650:
                u=clamp((t-650)/5000)
                rise=1000*u**1.65
                perspective=1-(1-FLIGHT_SCALE)*ease(u/.36)
                self._draw(destino,x=x+16*math.sin(t/340),y=y-rise,image=self.banco.ghost,sx=perspective,sy=perspective,alpha=166)
        elif k=='explosion':
            self._draw(destino,'tiznado' if self.destruido(ahora) else 'cuerpo',
                       x=x+2*math.sin(t/38) if t<950 else x)
        elif k=='rayo':
            name='rayo' if 500<=t<2350 and int((t-500)/70)%2==0 else 'cuerpo'
            self._draw(destino,name,x=x+3*math.sin(t/20) if 500<=t<2350 else x)
        elif k=='fuego':
            # Desplazamiento continuo para que la llama incluida en el PNG no quede fuera.
            u=ease(t/720)*(1-ease((t-3150)/650))
            self._draw(destino,'fuego' if 720<=t<3150 else 'cuerpo',x=x+FIRE_SHIFT_X*u,
                       y=y+2*math.sin(t/30) if 720<=t<3150 else y)
        elif k=='congelado':
            if t<550:
                self._draw(destino,x=x+3*math.sin(t/24))
            else:
                # Un PNG suministrado: cuatro fases de revelado, sin inventar anatomía.
                stage=min(4,1+int((t-550)/470))
                im,pos,mouth=self.banco.pose('hielo'); h=im.get_height(); cut=round(h*(4-stage)/4)
                if stage<4:
                    self._draw(destino)
                    sub=pygame.Rect(0,cut,im.get_width(),h-cut)
                    destino.blit(im,(pos[0],pos[1]+cut),sub)
                else:
                    destino.blit(im,pos)
                self.mouth=mouth
        elif k=='desmayo':
            if t<1100: self._draw(destino,x=x+12*math.sin(t/110),angle=8*math.sin(t/130))
            elif t<2250:
                p=clamp((t-1100)/1150); self._draw(destino,y=y+620*p*p,angle=-12*p)
            # Después de caer el lugar queda vacío hasta ESC.
        elif k=='gusto':
            b=math.sin(math.pi*clamp((t-450)/650))
            self._draw(destino,'like' if t>=450 else 'cuerpo',y=y-14*b, sx=1+.018*b,sy=1-.018*b)
        elif k=='vomito':
            if t < 850:
                # Náusea previa: leve temblor usando el primer cuadro.
                self._draw(destino,'vomito_1', x=x+2*math.sin(t/34), y=y+2*math.sin(t/52), angle=-2*math.sin(t/80))
            elif t < 1900:
                # Chorro principal: frame 2 con pequeñas sacudidas rítmicas.
                phase=(t-850)
                self._draw(destino,'vomito_2', x=x-3+4*math.sin(phase/55), y=y+2*math.sin(phase/43), angle=-3.5*math.sin(phase/90))
            elif t < 3200:
                # Impacto y continuación: frame 3.
                phase=(t-1900)
                self._draw(destino,'vomito_3', x=x-10+3*math.sin(phase/60), y=y+2*math.sin(phase/47), angle=-4.0+1.2*math.sin(phase/120))
            else:
                # Exhausto: frame 4 con balanceo mareado.
                phase=(t-3200)
                self._draw(destino,'vomito_4', x=x+5*math.sin(phase/280), y=y+2*math.sin(phase/170), angle=3.0*math.sin(phase/330))
        else: self._draw(destino)

    def fondo_efectos(self,destino,now):
        t=self.elapsed(now); k=self.tipo
        if k=='rayo' and 200<=t<500:
            veil=pygame.Surface(destino.get_size(),pygame.SRCALPHA);veil.fill((10,15,36,80));destino.blit(veil,(0,0))
        if k in ('celestial','fantasma') and 350<t<5600:
            beam=pygame.Surface(destino.get_size(),pygame.SRCALPHA)
            color=(255,218,118) if k=='celestial' else (137,226,255)
            for width,alpha in [(230,18),(156,22),(88,32),(42,40)]:
                pygame.draw.polygon(beam,(*color,alpha),[(CHARACTER_X-width//4,0),(CHARACTER_X+width//4,0),(CHARACTER_X+width, BAR_Y),(CHARACTER_X-width,BAR_Y)])
            destino.blit(beam,(0,0))

    def _particles(self,s,now,start,end,origin,palette,count=35,mode='spark'):
        t=self.elapsed(now)
        if not start<=t<end:return
        for a,b,c,d in self.seeds[:count]:
            life=.45+1.0*b
            age=((t-start)/1000 + a*life)%life; p=age/life
            if mode=='smoke':
                xx=origin[0]+(a-.5)*50+math.sin(p*5+c*5)*22; yy=origin[1]-p*(65+90*b); size=round(8+25*p)
            elif mode=='snow':
                xx=origin[0]+(a-.5)*240+math.sin(p*6)*12; yy=origin[1]-220+p*240; size=2+int(c*4)
            elif mode=='vomit':
                xx=origin[0]+p*(85+100*b); yy=origin[1]-p*(65+45*a)+p*p*(195+80*b); size=3+int(c*6)
                yy=min(421,yy)
            elif mode=='fire':
                xx=origin[0]+p*(90+110*b); yy=origin[1]+(a-.5)*(15+75*p)-15*p; size=2+int(c*8*(1-p))
            elif mode=='fall':
                xx=origin[0]+(a-.5)*230; yy=origin[1]+p*310; size=2+int(c*5)
            else:
                angle=a*math.tau; xx=origin[0]+math.cos(angle)*p*(45+120*b); yy=origin[1]+math.sin(angle)*p*(45+100*b); size=2+int(c*5)
            col=palette[int(d*len(palette))%len(palette)]; alpha=max(0,round(220*(1-p)))
            pygame.draw.rect(s,(*col,alpha),(round(xx),round(yy),max(1,size),max(1,size)))

    def dibujar_frente(self,destino,ahora):
        t=self.elapsed(ahora); k=self.tipo; x=CHARACTER_X; y=CHARACTER_Y
        s=pygame.Surface(destino.get_size(),pygame.SRCALPHA)
        if k=='explosion':
            if 740<=t<1650:
                p=(t-740)/910
                for a,b,c,d in self.seeds:
                    angle=a*math.tau;r=p*(170+650*b);xx=x+math.cos(angle)*r;yy=220+math.sin(angle)*r
                    size=max(2,round((18+60*c)*(1-p)))
                    pygame.draw.rect(s,((255,220,105),(255,130,25),(145,52,14),(65,41,32))[int(d*4)%4],(round(xx),round(yy),size,size))
                for radius,col in [(round(75+200*p),(175,43,10,170)),(round(50+145*p),(255,104,15,185)),(round(25+90*p),(255,224,99,210))]:
                    pygame.draw.circle(s,col,(x,230),radius, max(1,round(15*(1-p))))
            if 815<=t<3300:
                p=clamp((t-815)/2485)
                for a,b,c,d in self.seeds[:70]:
                    xx=round(a*destino.get_width()); yy=round(120+b*340-p*140); r=round(35+75*c+35*p)
                    pygame.draw.circle(s,(26,24,24,round(180*(1-p))), (xx,yy),r)
            self._particles(s,ahora,2500,10**9,(x,132),[(78,76,75),(112,109,105)],17,'smoke')
        elif k=='rayo':
            if 500<=t<2350:
                if int(t/70)%2==0:
                    pts=[(x,0),(x-35,55),(x+20,85),(x-8,125),(x+11,151)]
                    pygame.draw.lines(s,(80,158,255,170),False,pts,11);pygame.draw.lines(s,(245,250,255,255),False,pts,4)
                self._particles(s,ahora,500,2350,(x,230),[(111,224,255),(255,246,144),(250,252,255)],48)
            self._particles(s,ahora,2350,4300,(x,132),[(85,85,85),(150,150,150)],20,'smoke')
        elif k=='fuego':
            mx,my=self.mouth; origin=(mx+MOUTH_OFFSET_X,my+MOUTH_OFFSET_Y)
            self._particles(s,ahora,720,3150,origin,[(255,245,137),(255,177,45),(247,77,20)],65,'fire')
            self._particles(s,ahora,3150,4600,origin,[(90,84,79),(125,119,108)],18,'smoke')
        elif k=='congelado':
            self._particles(s,ahora,0,550,self.mouth,[(210,245,255),(250,252,255)],18,'smoke')
            self._particles(s,ahora,550,4500,(x,y-35),[(178,227,250),(230,250,255),(113,192,226)],44,'snow')
        elif k=='desmayo':
            self._particles(s,ahora,2200,3850,(x,BAR_Y-4),[(190,165,130),(255,225,119)],25,'smoke')
        elif k=='vomito':
            # Gotas y salpicaduras extra sobre la barra real del juego.
            self._particles(s,ahora,900,3100,self.mouth,[(120,150,35),(176,193,55),(99,114,24)],70,'vomit')
            if t>=1500:
                # Charco / salpicadura alineado sobre el mostrador real, evitando una segunda barra.
                for a,b,c,d in self.seeds[:32]:
                    pygame.draw.rect(s,(128+int(c*35),140+int(c*35),42,200),(min(990,round(x-12+a*170)),round(404+b*18),3+round(d*11),2+round(c*4)))
                for a,b,c,d in self.seeds[:18]:
                    xx=round(x+30+(a-.5)*160); yy=round(395+b*20); rr=max(2,round(4+7*c))
                    pygame.draw.ellipse(s,(138,157,54,145),(xx,yy,rr*3,rr))
        elif k=='gusto':
            self._particles(s,ahora,450,3500,(x,225),[(255,228,133),(255,192,58),(255,252,207)],36)
        elif k in ('celestial','fantasma'):
            self._particles(s,ahora,600,10**9,(x,35),[(255,230,157),(255,251,217)] if k=='celestial' else [(145,229,255),(231,249,255)],34,'fall')
        destino.blit(s,(0,0))

    def overlay(self,destino,ahora,modo):
        if modo=='dim': self.fondo_efectos(destino,ahora); return
        t=self.elapsed(ahora); color=None
        if self.tipo=='explosion' and 740<=t<950:
            color=(255,255,255,255) if t<825 else (255,197,110,round(220*(950-t)/125))
        elif self.tipo=='congelado' and 550<=t<750:color=(167,240,255,round(125*(750-t)/200))
        elif self.tipo=='fuego' and 720<=t<3150:color=(255,112,22,18+round(10*math.sin(t/85)))
        if color:
            veil=pygame.Surface(destino.get_size(),pygame.SRCALPHA);veil.fill(color);destino.blit(veil,(0,0))
