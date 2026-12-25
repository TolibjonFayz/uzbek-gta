"""4-qadam: solishtirish uchun openstreetmap.org rasmi (oz sonli plitka, bir marta yuklanadi va keshlanadi) -> bizning proyeksiyaga qayta tortiladi.
Rasm o'yinga KIRMAYDI. © OpenStreetMap contributors."""
import io, math, pathlib, sys, time, urllib.request
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
import geo
sys.stdout.reconfigure(encoding='utf8'); ROOT = pathlib.Path(__file__).resolve().parents[2]; C = ROOT / 'data/raw/tiles'; Z = 16; S = 1; X0, Z0, X1, Z1 = geo.view()   # S px/m
def main():
    C.mkdir(parents=True, exist_ok=True); n = 2 ** Z
    gx, gz = np.meshgrid(np.arange(X0, X1, 1 / S), np.arange(Z0, Z1, 1 / S)); lon, lat = geo.to_ll(gx, gz)
    X = (np.asarray(lon) + 180) / 360 * n; Y = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n
    x0, x1, y0, y1 = int(X.min()), int(X.max()), int(Y.min()), int(Y.max()); im = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256, 3), np.uint8); k = 0
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            f = C / f'{Z}_{x}_{y}.png'
            if not f.exists():
                r = urllib.request.Request(f'https://tile.openstreetmap.org/{Z}/{x}/{y}.png', headers={'User-Agent': 'mapgen-compare/1.0 (one-off map check)'}); f.write_bytes(urllib.request.urlopen(r, timeout=30).read()); k += 1; time.sleep(0.12)
            im[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = np.asarray(Image.open(f).convert('RGB'))
    o = np.stack([map_coordinates(im[..., c], [(Y - y0) * 256 - 0.5, (X - x0) * 256 - 0.5], order=1) for c in range(3)], -1)
    Image.fromarray(o.astype(np.uint8)).save(ROOT / 'data/build/osm_ref.png'); print('plitkalar', (x1 - x0 + 1) * (y1 - y0 + 1), 'yangi', k, 'rasm', o.shape)
if __name__ == '__main__': main()
