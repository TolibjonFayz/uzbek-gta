"""Koordinata tizimi — butun pipeline faqat shu moduldan foydalanadi.
WGS84 -> markazi config.origin bo'lgan mahalliy Transverse Mercator (k = 1, metr).  Web Mercator va gradus HECH QAYERDA ishlatilmaydi.
O'yin o'qlari:  X = sharq,  Y = tepa,  Z = janub (= -shimol).  1 birlik = 1 metr. Bu o'ng qo'l tizimi, ya'ni ko'zgu emas."""
import json, math, pathlib
import numpy as np
from pyproj import Geod, Transformer
import shapely
CFG = json.loads((pathlib.Path(__file__).parent / 'config.json').read_text(encoding='utf8')); O = CFG['origin']; TILE = CFG['tile']
PROJ = f"+proj=tmerc +lat_0={O['lat']} +lon_0={O['lon']} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs"
_f = Transformer.from_crs('EPSG:4326', PROJ, always_xy=True); _i = Transformer.from_crs(PROJ, 'EPSG:4326', always_xy=True); GEOD = Geod(ellps='WGS84')
def to_en(lon, lat): return _f.transform(lon, lat)                       # -> sharq, shimol (m)
def to_game(lon, lat): e, n = _f.transform(lon, lat); return e, -n       # -> x, z
def to_ll(x, z): return _i.transform(x, -z)                              # x, z -> lon, lat
def geom_en(g): return shapely.transform(g, lambda c: np.column_stack(_f.transform(c[:, 0], c[:, 1])))
def tile_of(x, z): return math.floor(x / TILE), math.floor(z / TILE)     # bo'lak raqami; geometriya bo'lak burchagiga nisbatan saqlanadi

def area_ll():
    """quriladigan hudud: config.areas to'rtburchaklari birlashmasi (lon, lat). 'pilot' — faqat yuklash/ko'rish uchun umumiy chegara"""
    g = shapely.union_all([shapely.box(a['west'], a['south'], a['east'], a['north']) for a in CFG['areas'].values()]); assert g.geom_type == 'Polygon', 'hududlar ulanmagan'; assert not g.interiors, f'hududda teshik bor: {[tuple(round(v, 4) for v in r.bounds) for r in g.interiors]}'; return g

def view(m=8):
    """2D rasmlar chegarasi (o'yin metri): x0, z0, x1, z1"""
    b = CFG['pilot']; x0, z0 = to_game(b['west'], b['north']); x1, z1 = to_game(b['east'], b['south']); return math.floor(x0) - m, math.floor(z0) - m, math.ceil(x1) + m, math.ceil(z1) + m
