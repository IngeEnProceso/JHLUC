"""Procesamiento reproducible de los 6 assets aportados. No se dibuja anatomía.

- Elimina solo el blanco conectado a los bordes (flood-fill) para preservar blancos internos.
- Recorta el spritesheet 2x2 de reacciones y el sheet 2x2/4 fases de vómito.
- Conserva anclas independientes para mantener alineación de hombros/cintura.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy.ndimage import binary_propagation

ROOT = Path(__file__).resolve().parents[1] / 'assets'
SOURCE = ROOT / 'sources'

def transparent_border(img):
    rgb = np.array(img.convert('RGB'))
    light = (rgb.min(axis=2) >= 237) & (np.ptp(rgb.astype(np.int16), axis=2) <= 19)
    seed = np.zeros(light.shape, bool)
    seed[0,:] = light[0,:]; seed[-1,:] = light[-1,:]
    seed[:,0] = light[:,0]; seed[:,-1] = light[:,-1]
    bg = binary_propagation(seed, mask=light)
    alpha = np.where(bg, 0, 255).astype('uint8')
    return Image.fromarray(np.dstack([rgb,alpha]), 'RGBA')

# Anclas: centro de cintura o línea de barra visible según el sprite.
# La escala canónica equivale a 550 px desde cabello hasta cintura / línea base.
specs = {
    'cuerpo': ('jonathan_cuerpo.jpg', None, (421,650), 550, (421,267)),
    'like': ('jonathan_like.jpg', None, (421,650), 550, (421,263)),
    'tiznado': ('jonathan_tiznado.jpg', None, (421,650), 550, (421,279)),
    'celestial': ('jonathan_reacciones_sheet.jpg', (0,0,424,632), (225,341), 247, (225,175)),
    'fuego': ('jonathan_reacciones_sheet.jpg', (424,0,848,632), (592,360), 241, (630,212)),
    'hielo': ('jonathan_reacciones_sheet.jpg', (0,632,424,1264), (224,966), 249, (224,795)),
    'rayo': ('jonathan_reacciones_sheet.jpg', (424,632,848,1264), (623,960), 250, (623,800)),
    # Asset final de vómito aislado (el archivo entregado es 2x2; se procesa por cuadrantes funcionales).
    'vomito_1': ('jonathan_vomito_sheet.png', (40,206,424,490), (184,450), 250, (176,316)),
    'vomito_2': ('jonathan_vomito_sheet.png', (424,242,786,632), (585,478), 250, (577,327)),
    'vomito_3': ('jonathan_vomito_sheet.png', (67,654,397,929), (226,856), 250, (218,761)),
    'vomito_4': ('jonathan_vomito_sheet.png', (554,632,829,888), (710,835), 250, (725,725)),
}

def main():
    info = {}
    for name,(file,quad,anchor,height,mouth) in specs.items():
        im = Image.open(SOURCE/file)
        qx,qy = (quad[0],quad[1]) if quad else (0,0)
        if quad: im=im.crop(quad)
        im=transparent_border(im)
        box=im.getbbox(); im=im.crop(box)
        x0,y0=qx+box[0],qy+box[1]
        out=f'jonathan_{name}.png'; im.save(ROOT/out)
        info[name]={'file':out,'anchor':[anchor[0]-x0,anchor[1]-y0],
                    'mouth':[mouth[0]-x0,mouth[1]-y0], 'factor':550/height,
                    'size':list(im.size),'crop':[x0,y0,qx+box[2],qy+box[3]]}
    Image.open(SOURCE/'bar_destruido.jpg').convert('RGB').save(ROOT/'bar_destruido.png')
    (ROOT/'sprites.json').write_text(json.dumps(info,indent=2),encoding='utf-8')

if __name__=='__main__': main()
