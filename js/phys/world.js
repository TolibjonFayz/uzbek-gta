// ============ PhysWorld — nur va nuqta so'rovlari ============
// Dunyo = cheksiz yer tekisligi (y = 0) + burilgan qutilar (bordyur, rampa, qiyalik, devor) + yuza zonalari.
// Qutilar 16 m li to'rga joylanadi, so'rovlar xotira ajratmaydi.
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, CELL = 16;

  // yuza turlari: ilashish koeffitsiyenti, dumalash qarshiligi, g'adir-budurlik (4-bo'limdagi jadval)
  P.SURFACES = [
    { id: 'asphalt', name: 'Quruq asfalt', grip: 1.00, roll: 0.012, rough: 0.0, color: 0x4a4d52 },
    { id: 'wet', name: "Ho'l asfalt", grip: 0.75, roll: 0.014, rough: 0.0, color: 0x2f3844 },
    { id: 'gravel', name: "Shag'al", grip: 0.65, roll: 0.035, rough: 0.6, color: 0x8b8478 },
    { id: 'dirt', name: 'Tuproq', grip: 0.70, roll: 0.030, rough: 0.5, color: 0x7a5c3e },
    { id: 'grass', name: "O't", grip: 0.55, roll: 0.060, rough: 0.4, color: 0x5e7049 },
    { id: 'sand', name: 'Qum', grip: 0.50, roll: 0.120, rough: 0.3, color: 0xcdb27a },
    { id: 'snow', name: 'Qor', grip: 0.35, roll: 0.040, rough: 0.2, color: 0xe8edf2 },
    { id: 'ice', name: 'Muz', grip: 0.15, roll: 0.010, rough: 0.0, color: 0xa9d3e4 }
  ];
  P.SURF = {}; P.SURFACES.forEach(function (s, i) { P.SURF[s.id] = i; });

  function World(groundSurf) { this.ground = P.SURF[groundSurf || 'asphalt']; this.y0 = 0;   /* yer tekisligi balandligi */ this.boxes = []; this.zones = []; this.grid = new Map(); this.none = []; this.free = []; }
  var W = World.prototype;

  // o: { x, y, z: markaz; hx, hy, hz: yarim o'lcham; yaw, pitch, roll; surf; tag }
  W.addBox = function (o) {
    var b = new P.RigidBody(1, [1, 1, 1]); b.setPose(o.x, o.y, o.z, o.yaw || 0, o.pitch || 0, o.roll || 0);
    var box = { x: o.x, y: o.y, z: o.z, hx: o.hx, hy: o.hy, hz: o.hz, R: b.R, surf: P.SURF[o.surf || 'asphalt'], tag: o.tag || '', q: b.q, wall: !!o.wall, off: false, slab: o.slab || 0, ref: o.ref || null };
    var i = this.free.length ? this.free.pop() : this.boxes.length, R = b.R; this.boxes[i] = box; box.i = i; var ex = Math.abs(R[0]) * o.hx + Math.abs(R[3]) * o.hy + Math.abs(R[6]) * o.hz, ez = Math.abs(R[2]) * o.hx + Math.abs(R[5]) * o.hy + Math.abs(R[8]) * o.hz;
    var x0 = Math.floor((o.x - ex - 1.5) / CELL), x1 = Math.floor((o.x + ex + 1.5) / CELL), z0 = Math.floor((o.z - ez - 1.5) / CELL), z1 = Math.floor((o.z + ez + 1.5) / CELL);
    for (var a = x0; a <= x1; a++) for (var c = z0; c <= z1; c++) {
      var k = a * 100003 + c, l = this.grid.get(k);
      if (!l) this.grid.set(k, l = []);
      l.push(i);
    }
    box.c = [x0, x1, z0, z1]; return box;
  };
  // xaritaning uzoqlashgan bo'lagi: qutilari to'rdan ham, xotiradan ham chiqadi
  W.removeBoxes = function (list) {
    for (var n = 0; n < list.length; n++) { var b = list[n], c = b.c; if (this.boxes[b.i] !== b) continue; for (var a = c[0]; a <= c[1]; a++) for (var e = c[2]; e <= c[3]; e++) { var k = a * 100003 + e, l = this.grid.get(k), j = l ? l.indexOf(b.i) : -1; if (j >= 0) { l.splice(j, 1); if (!l.length) this.grid.delete(k); } } b.off = true; this.boxes[b.i] = null; this.free.push(b.i); }
  };
  // vertikal devor/ustun (AABB yoki burilgan): faqat yon tomondan to'qnashadi
  W.addWall = function (x, z, hx, hz, h, yaw, ref) { return this.addBox({ x: x, y: (h || 3) / 2, z: z, hx: hx, hy: (h || 3) / 2, hz: hz, yaw: yaw || 0, wall: true, tag: 'wall', ref: ref }); };
  // trotuar: tekis plita, cheti `bevel` metr qiya — past mashina ham bamper bilan urilmay chiqadi
  W.addSlab = function (x0, x1, z0, z1, h, bevel, surf) { return this.addBox({ x: (x0 + x1) / 2, y: h / 2, z: (z0 + z1) / 2, hx: (x1 - x0) / 2, hy: h / 2, hz: (z1 - z0) / 2, slab: bevel, surf: surf || 'asphalt', tag: 'slab' }); };
  // plita balandligi va normali: h.y, h.nx, h.nz
  function slabAt(b, x, z, h) {
    var dx = b.hx - Math.abs(x - b.x), dz = b.hz - Math.abs(z - b.z); if (dx <= 0 || dz <= 0) return 0;
    var H = b.hy * 2, m = dx < dz ? dx : dz, t = m / b.slab; h.nx = h.nz = 0; h.ny = 1; if (t >= 1) return H;
    var g = H / b.slab, q = 1 / Math.sqrt(1 + g * g); h.ny = q; if (dx < dz) h.nx = (x > b.x ? 1 : -1) * g * q; else h.nz = (z > b.z ? 1 : -1) * g * q; return H * t;
  }
  var sl = { nx: 0, ny: 1, nz: 0 }, gh = { nx: 0, ny: 1, nz: 0 };
  W.addZone = function (x0, x1, z0, z1, surf) { this.zones.push({ x0: x0, x1: x1, z0: z0, z1: z1, surf: P.SURF[surf] }); };
  W.cell = function (x, z) { return this.grid.get(Math.floor(x / CELL) * 100003 + Math.floor(z / CELL)) || this.none; };
  W.surfaceAt = function (x, z) {
    if (this.surfaceFn) return this.surfaceFn(x, z);
    for (var i = this.zones.length - 1; i >= 0; i--) { var s = this.zones[i]; if (x >= s.x0 && x <= s.x1 && z >= s.z0 && z <= s.z1) return s.surf; }
    return this.ground;
  };

  // nur: h = { hit, t, nx, ny, nz, surf }. Quti ichidan boshlangan nur o'sha qutini e'tiborsiz qoldiradi.
  W.raycast = function (ox, oy, oz, dx, dy, dz, len, h) {
    h.hit = false; h.t = len; h.box = -1;
    if (this.heightFn) {                                       // relyef: nur deyarli tik, ikki marta aniqlashtiriladi
      if (dy < -0.05) { var gy = this.heightFn(ox, oz, gh, oy), t9 = (gy - oy) / dy; gy = this.heightFn(ox + dx * t9, oz + dz * t9, gh, oy); t9 = (gy - oy) / dy; if (t9 >= 0 && t9 <= len) { h.hit = true; h.t = t9; h.nx = gh.nx; h.ny = gh.ny; h.nz = gh.nz; h.surf = gh.under ? 0 : this.surfaceAt(ox + dx * t9, oz + dz * t9); } }
    } else if (dy < -1e-6 && oy >= this.y0) {
      var t = (this.y0 - oy) / dy;
      if (t <= len) { h.hit = true; h.t = t; h.nx = 0; h.ny = 1; h.nz = 0; h.surf = this.surfaceAt(ox + dx * t, oz + dz * t); }
    }
    var l = this.cell(ox + dx * len * 0.5, oz + dz * len * 0.5);
    for (var i = 0; i < l.length; i++) {
      var b = this.boxes[l[i]]; if (b.off) continue;
      if (b.slab) {                                           // qiya chetli plita: nur kesishgan nuqtadagi balandlik
        if (dy > -0.2) continue; var ts = (oy - b.hy * 2) / -dy, hs = slabAt(b, ox + dx * ts, oz + dz * ts, sl); if (hs <= 0) { ts = oy / -dy; hs = slabAt(b, ox + dx * ts, oz + dz * ts, sl); if (hs <= 0) continue; } ts = (oy - hs) / -dy;
        if (ts >= 0 && ts < h.t) { h.hit = true; h.t = ts; h.nx = sl.nx; h.ny = sl.ny; h.nz = sl.nz; h.surf = b.surf; h.box = l[i]; } continue;
      }
      var R = b.R, px = ox - b.x, py = oy - b.y, pz = oz - b.z, t0 = -1e9, t1 = h.t, ax = -1, sg = 0, ok = true;
      for (var a = 0; a < 3; a++) {
        var j = a * 3, o = R[j] * px + R[j + 1] * py + R[j + 2] * pz, d = R[j] * dx + R[j + 1] * dy + R[j + 2] * dz, e = a === 0 ? b.hx : a === 1 ? b.hy : b.hz;
        if (Math.abs(d) < 1e-9) { if (Math.abs(o) > e) { ok = false; break; } continue; }
        var u = (-e - o) / d, v = (e - o) / d, s = -1;
        if (u > v) { var m = u; u = v; v = m; s = 1; }
        if (u > t0) { t0 = u; ax = a; sg = s; }
        if (v < t1) t1 = v;
        if (t0 > t1) { ok = false; break; }
      }
      if (!ok || ax < 0 || t0 < 0 || t0 >= h.t) continue;
      var n = ax * 3;
      h.hit = true; h.t = t0; h.nx = R[n] * sg; h.ny = R[n + 1] * sg; h.nz = R[n + 2] * sg; h.surf = b.surf; h.box = l[i];
    }
    return h.hit;
  };

  // nuqta kontakti: h = { depth, nx, ny, nz, surf }; depth > 0 — ichkarida
  // noSlab: mashina g'ildiraklarida turganda bamper trotuar chetiga ilinmaydi (g'ildiraklar olib chiqadi)
  W.pointContact = function (x, y, z, h, noSlab) {
    h.nx = 0; h.ny = 1; h.nz = 0; h.box = -1; h.depth = (this.heightFn ? this.heightFn(x, z, h, y) : this.y0) - y;
    var l = this.cell(x, z);
    for (var i = 0; i < l.length; i++) {
      var b = this.boxes[l[i]]; if (b.wall || b.off) continue;
      if (b.slab) { if (!noSlab && y < b.hy * 2) { var hs = slabAt(b, x, z, sl) - y; if (hs > h.depth) { h.depth = hs; h.nx = sl.nx; h.ny = sl.ny; h.nz = sl.nz; h.box = l[i]; } } continue; }
      var R = b.R, px = x - b.x, py = y - b.y, pz = z - b.z;
      var a = R[0] * px + R[1] * py + R[2] * pz, c = R[3] * px + R[4] * py + R[5] * pz, d = R[6] * px + R[7] * py + R[8] * pz;
      var da = b.hx - Math.abs(a), dc = b.hy - Math.abs(c), dd = b.hz - Math.abs(d);
      if (da <= 0 || dc <= 0 || dd <= 0) continue;
      var k = dc <= da && dc <= dd ? 3 : da <= dd ? 0 : 6, dep = k === 3 ? dc : k === 0 ? da : dd, sg = (k === 3 ? c : k === 0 ? a : d) < 0 ? -1 : 1;
      if (dep > h.depth) { h.depth = dep; h.nx = R[k] * sg; h.ny = R[k + 1] * sg; h.nz = R[k + 2] * sg; h.box = l[i]; }
    }
    return h.depth > 0;
  };
  P.World = World;
})(typeof window !== 'undefined' ? window : globalThis);
