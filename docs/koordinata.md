# Koordinata tizimi

- **Markaz:** 41.3111 N, 69.2797 E — Amir Temur xiyoboni ichida (OSM way 802384567), haykaldan 9.6 m.
- **Proyeksiya:** WGS84 → mahalliy Transverse Mercator, k = 1. Web Mercator va gradus masofa uchun ishlatilmaydi.
- **O'qlar:** x = sharq, y = tepa, z = janub (shimol = −z). 1 birlik = 1 metr. O'ng qo'l tizimi, ko'zgu emas.
- **Balandlik:** y = 0 markazdagi yer sathi (5-qadamda relyefdan olinadi).
- **Bo'laklar:** 250 × 250 m, raqami `floor(x/250), floor(z/250)`. Geometriya bo'lak burchagiga nisbatan saqlanadi, sahna markazi mashina bilan suriladi (suzuvchi markaz).
- **Kod:** Python `tools/mapgen/geo.py`, JS `js/geo/proj.js`. Tekshiruv: `tools/mapgen/test_geo.py`.
