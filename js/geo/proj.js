// ============ Koordinata: WGS84 <-> o'yin metri (tools/mapgen/geo.py bilan bir xil) ============
// Mahalliy Transverse Mercator (Krüger qatori, 4-tartib), markaz — Amir Temur maydoni.
// O'qlar: x = sharq, y = tepa, z = janub. F9 rejimi va "lat/lon ga teleport" shundan foydalanadi.
(function (root) {
  var G = root.G = root.G || {}, D = Math.PI / 180, a = 6378137, f = 1 / 298.257223563, n = f / (2 - f), n2 = n * n, n3 = n2 * n, n4 = n3 * n, e = Math.sqrt(f * (2 - f));
  var A = a / (1 + n) * (1 + n2 / 4 + n4 / 64);
  var al = [n / 2 - 2 * n2 / 3 + 5 * n3 / 16 + 41 * n4 / 180, 13 * n2 / 48 - 3 * n3 / 5 + 557 * n4 / 1440, 61 * n3 / 240 - 103 * n4 / 140, 49561 * n4 / 161280];
  var be = [n / 2 - 2 * n2 / 3 + 37 * n3 / 96 - n4 / 360, n2 / 48 + n3 / 15 - 437 * n4 / 1440, 17 * n3 / 480 - 37 * n4 / 840, 4397 * n4 / 161280];
  function conf(la) { var s = Math.sin(la); return Math.sinh(Math.atanh(s) - e * Math.atanh(e * s)); }          // konform kenglik tangensi
  function xi0(lat) { var x = Math.atan(conf(lat * D)), s = x, i; for (i = 0; i < 4; i++) s += al[i] * Math.sin(2 * (i + 1) * x); return s; }
  G.geo = { origin: { lat: 41.3111, lon: 69.2797 },
    toGame: function (lat, lon) {
      var t = conf(lat * D), dl = (lon - this.origin.lon) * D, x = Math.atan2(t, Math.cos(dl)), y = Math.asinh(Math.sin(dl) / Math.sqrt(t * t + Math.cos(dl) * Math.cos(dl))), X = x, Y = y, i, k;
      for (i = 0; i < 4; i++) { k = 2 * (i + 1); X += al[i] * Math.sin(k * x) * Math.cosh(k * y); Y += al[i] * Math.cos(k * x) * Math.sinh(k * y); }
      return { x: A * Y, z: -A * (X - xi0(this.origin.lat)) };
    },
    toLatLon: function (gx, gz) {
      var X = -gz / A + xi0(this.origin.lat), Y = gx / A, x = X, y = Y, i, k; for (i = 0; i < 4; i++) { k = 2 * (i + 1); x -= be[i] * Math.sin(k * X) * Math.cosh(k * Y); y -= be[i] * Math.cos(k * X) * Math.sinh(k * Y); }
      var s = Math.sinh(y), c = Math.cos(x), t = Math.sin(x) / Math.sqrt(s * s + c * c), u = t;
      for (i = 0; i < 6; i++) { var la = Math.atan(u), d = conf(la) - t; u -= d * Math.sqrt(1 + u * u) / Math.sqrt(1 + conf(la) * conf(la)) * (1 - e * e * Math.sin(la) * Math.sin(la)) / (1 - e * e); }
      return { lat: Math.atan(u) / D, lon: this.origin.lon + Math.atan2(s, c) / D };
    } };
})(typeof window !== 'undefined' ? window : globalThis);
