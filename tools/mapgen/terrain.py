"""5-qadam: relyef. Copernicus DSM -> bino/daraxt do'ngliklari olib tashlangan silliq yer, 12.5 m uchburchak to'r (TIN).
Butun yer geometriyasi va fizika AYNAN shu to'rdan o'qiydi, shuning uchun yer yo'ldan chiqib qolmaydi."""
import json, pathlib
import numpy as np, rasterio
from scipy import ndimage as ndi
import geo
ROOT = pathlib.Path(__file__).resolve().parents[2]; C = 12.5
class Terrain:
    def __init__(s, x0, z0, x1, z1):
        T = geo.TILE; s.x0, s.z0 = np.floor(x0 / T) * T, np.floor(z0 / T) * T; s.nx = int((np.ceil(x1 / T) * T - s.x0) / C) + 1; s.nz = int((np.ceil(z1 / T) * T - s.z0) / C) + 1
        M = 40; gx, gz = np.meshgrid(s.x0 + (np.arange(-M, s.nx + M)) * C, s.z0 + (np.arange(-M, s.nz + M)) * C, indexing='ij'); lon, lat = geo.to_ll(gx, gz)
        with rasterio.open(ROOT / 'data/raw' / geo.CFG['sources']['dem']['file']) as d:
            a = d.read(1).astype(float); inv = ~d.transform; c, r = inv * (np.asarray(lon), np.asarray(lat))
        raw = ndi.map_coordinates(a, [r - .5, c - .5], order=1)
        low = ndi.percentile_filter(raw, 25, size=17)                 # ~210 m oynada past chorak: tom va daraxt tepalari chiqib ketadi
        h = ndi.gaussian_filter(low, 6.5)                             # sigma ~80 m
        o = ndi.map_coordinates(h, [[(0 - s.x0) / C + M], [(0 - s.z0) / C + M]], order=1)[0]
        s.h = np.round(h[M:-M, M:-M] - o, 3); s.raw_std = float((raw - low).std()); s.zero = float(o); s.raw = raw[M:-M, M:-M] - o
    def H(s, x, z):
        u, v = (np.asarray(x, float) - s.x0) / C, (np.asarray(z, float) - s.z0) / C; i, j = np.clip(np.floor(u).astype(int), 0, s.nx - 2), np.clip(np.floor(v).astype(int), 0, s.nz - 2); u, v = u - i, v - j
        a, b, c, d = s.h[i, j], s.h[i + 1, j], s.h[i, j + 1], s.h[i + 1, j + 1]
        return np.where(u >= v, a + (b - a) * u + (d - b) * v, a + (d - c) * u + (c - a) * v)
