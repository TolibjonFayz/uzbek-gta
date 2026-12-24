// ============ Sinov poligoni (geometriya) — testlar ham, track.html ham aynan shuni ishlatadi ============
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, D = Math.PI / 180;
  P.TRACK = {
    straight: { x: 0, z: 0, len: 1000 },
    slalom: { x: 60, z: 25, n: 12, step: 18 },
    circle: { x: -110, z: -110, r: 50 },
    hairpin: { x: 420, z: -90, r: 9 },
    curbs: { z: -25, x: [30, 48, 66, 84], h: [0.08, 0.12, 0.16, 0.24] },
    ramp: { x: 60, z: -50, len: 12, w: 6, deg: 11 },
    slope: { x: 60, z: 62, len: 34, w: 12, deg: 15 },
    wall: { x: 260, z: 60, len: 90, deg: 20, h: 1.4 },
    strip: { x: 40, z: 100, len: 40, w: 10 }
  };
  P.buildTestTrack = function () {
    var W = new P.World('asphalt'), T = P.TRACK, i;
    T.curbs.x.forEach(function (x, k) { W.addBox({ x: x, y: T.curbs.h[k] / 2, z: T.curbs.z, hx: 2, hy: T.curbs.h[k] / 2, hz: 5, tag: 'curb' }); });
    // rampa: qiya plita, orqa uchi yerga botirilgan; ortida tik tushish
    var r = T.ramp, a = r.deg * D, t = 0.5, cx = r.len / 2 * Math.cos(a) + t * Math.sin(a), cy = r.len / 2 * Math.sin(a) - t * Math.cos(a);
    W.addBox({ x: r.x + cx, y: cy, z: r.z, hx: r.len / 2, hy: t, hz: r.w / 2, pitch: a, tag: 'ramp' });
    var s = T.slope; a = s.deg * D;
    W.addBox({ x: s.x + s.len / 2 * Math.cos(a) + t * Math.sin(a), y: s.len / 2 * Math.sin(a) - t * Math.cos(a), z: s.z, hx: s.len / 2, hy: t, hz: s.w / 2, pitch: a, tag: 'slope' });
    W.addBox({ x: T.wall.x, y: T.wall.h / 2, z: T.wall.z, hx: T.wall.len / 2, hy: T.wall.h / 2, hz: 0.5, yaw: T.wall.deg * D, wall: true, tag: 'wall' });
    // shpilka (hairpin) bordyurlari: ichki va tashqi yoy
    var h = T.hairpin;
    for (i = 0; i <= 12; i++) { var g = -Math.PI / 2 + Math.PI * i / 12; [h.r - 4.5, h.r + 4.5].forEach(function (R) { W.addBox({ x: h.x + R * Math.cos(g), y: 0.06, z: h.z + R * Math.sin(g), hx: 0.2, hy: 0.06, hz: R * Math.PI / 24 + 0.05, yaw: g, tag: 'curb' }); }); }
    P.SURFACES.forEach(function (f, k) { W.addZone(T.strip.x + k * T.strip.len, T.strip.x + (k + 1) * T.strip.len, T.strip.z - T.strip.w / 2, T.strip.z + T.strip.w / 2, f.id); });
    return W;
  };
})(typeof window !== 'undefined' ? window : globalThis);
