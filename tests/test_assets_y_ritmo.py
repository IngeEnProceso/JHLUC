"""Verificaciones sin abrir SDL: archivos, anclas, fases y reloj musical."""
import ast
import json
import math
import random
import struct
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def clase_pura(archivo, nombre, extra=None):
    tree = ast.parse((ROOT / archivo).read_text(encoding='utf-8'))
    nodes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == nombre]
    ns = {'json': json, 'Path': Path, **(extra or {})}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), archivo, 'exec'), ns)
    return ns[nombre]


class TestAssets(unittest.TestCase):
    def test_manifest_y_png(self):
        folder = ROOT/'assets'
        conf = json.loads((folder/'sprites.json').read_text())
        self.assertEqual(set(conf), {'cuerpo','like','tiznado','celestial','fuego','hielo','rayo','vomito_1','vomito_2','vomito_3','vomito_4'})
        for name, meta in conf.items():
            with self.subTest(sprite=name):
                header = (folder/meta['file']).read_bytes()[:26]
                self.assertEqual(header[:8], b'\x89PNG\r\n\x1a\n')
                self.assertEqual(struct.unpack('>II',header[16:24]), tuple(meta['size']))
                self.assertEqual(header[25], 6)  # RGBA
                for x,y in (meta['anchor'], meta['mouth']):
                    self.assertTrue(0<=x<meta['size'][0] and 0<=y<meta['size'][1])
                self.assertGreater(meta['factor'], 0)
        self.assertTrue((folder/'bar_destruido.png').is_file())
        self.assertTrue((folder/'bottles/carinoso.png').is_file())

    def test_fuego_ancla_no_centro_del_recorte(self):
        conf=json.loads((ROOT/'assets/sprites.json').read_text())
        fire=conf['fuego']
        self.assertLess(fire['anchor'][0],fire['size'][0]*.4)
        self.assertGreater(fire['mouth'][0],fire['anchor'][0])

    def test_transparencia_y_blancos_interiores(self):
        try:
            import numpy as np
            from PIL import Image
            from tools.prepare_sprites import transparent_border
        except ImportError:
            self.skipTest('Pillow, NumPy y SciPy solo requeridos para regenerar sprites')
        arr=np.full((9,9,3),255,dtype=np.uint8)
        arr[2:7,2:7]=[24,36,55]
        arr[4,4]=255
        a=np.asarray(transparent_border(Image.fromarray(arr)))[:,:,3]
        self.assertEqual(a[0,0],0)
        self.assertEqual(a[4,4],255)
        self.assertEqual(a[2,2],255)
        conf=json.loads((ROOT/'assets/sprites.json').read_text())
        for meta in conf.values():
            im=Image.open(ROOT/'assets'/meta['file'])
            self.assertEqual(im.mode,'RGBA')
            self.assertEqual(im.getchannel('A').getextrema(),(0,255))

    def test_reaccion_no_termina_antes_del_limite(self):
        from logica_reacciones import ETIQUETAS
        from config_visual import CHARACTER_X,CHARACTER_Y
        tree=ast.parse((ROOT/'reacciones.py').read_text())
        node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='DURACIONES' for t in n.targets))
        durations=ast.literal_eval(node.value)
        self.assertEqual(set(durations),set(ETIQUETAS))
        cls=clase_pura('reacciones.py','ReaccionVisual',{'ETIQUETAS':ETIQUETAS,'DURACIONES':durations,
                       'random':random,'math':math,'CHARACTER_X':CHARACTER_X,'CHARACTER_Y':CHARACTER_Y})
        for tipo, ms in durations.items():
            r=cls(tipo,1000,SimpleNamespace())
            self.assertFalse(r.terminada(1000+ms-1))
            self.assertTrue(r.terminada(1000+ms))
            self.assertEqual(r.vibracion(1000+ms),(0,0))
        r=cls('explosion',1000,SimpleNamespace())
        self.assertFalse(r.destruido(1814));self.assertTrue(r.destruido(1815));self.assertTrue(r.destruido(20000))

    def test_ritmo_pausa_reanuda_sin_desfase(self):
        cls=clase_pura('iluminacion.py','RitmoMusical');r=cls(ROOT/'assets/music/rhythm.json')
        names={p.name for p in (ROOT/'assets/music').glob('*.mp3')}
        self.assertEqual(set(r.pistas),names)
        for track in names:
            r.empezar(track,1000);before=r.pulso(1325,True)
            r.pausar(1325);self.assertEqual(r.pulso(1999,False),0);self.assertEqual(r.pulso(1999,True),0)
            r.reanudar(2325);self.assertAlmostEqual(r.pulso(2325,True),before)
            self.assertEqual(r.pulso(9999999,True),0)

if __name__=='__main__': unittest.main()
