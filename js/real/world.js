// ============ Haqiqiy Toshkent (pilot): assets/map bo'laklarini oqimda yuklash, relyef, to'qnashuv, buyumlar ============
// Hammasi tools/mapgen/build3d.py natijasidan. O'yin ichida hech narsa o'ylab topilmaydi.
(function () {
  var RX = G.RX = G.RX || {}, M = null, scene = null, tiles = {}, V = 41, LOAD = G.IS_TOUCH ? 520 : 950, DROP = G.IS_TOUCH ? 760 : 1250, DET = G.IS_TOUCH ? 110 : 190; G.REAL = true;
  function gz(url, type) { return fetch(url).then(function (r) { if (!r.ok) throw new Error(url + ' ' + r.status); return new Response(r.body.pipeThrough(new DecompressionStream('gzip')))[type](); }); }
  RX.ready = gz('assets/map/map.json.gz?v=' + V, 'json').then(function (j) { M = RX.map = j; return gz('assets/map/ter.bin.gz?v=' + V, 'arrayBuffer'); }).then(prep); RX.gz = gz; RX.V = V;
  var wmr = G.whenModelsReady; G.whenModelsReady = function (cb) { wmr(function () { RX.ready.then(function () { return Promise.all(near(0, 0, 420).map(fetchTile)); }).then(cb).catch(function (e) { console.error('[xarita]', e); if (G.onLoadError) G.onLoadError(function () { location.reload(); }); }); }); };

  // --- relyef (TIN) va yuza rasteri ---
  var H, C, x0, z0, nx, nz; function prep(b) { var t = M.ter, u = new Uint8Array(b), N = t.nx * t.nz, i, p = 0, r = 0; H = new Float32Array(N); for (i = 0; i < N; i++) { var d = (u[i] | u[N + i] << 8) << 16 >> 16; if (i % t.nz === 0) p = r = r + d; else p += d; H[i] = p / 1000; } C = M.cell; x0 = t.x0; z0 = t.z0; nx = t.nx; nz = t.nz; }
  var gn = { x: 0, z: 0 };
  function ter(x, z) { var u = (x - x0) / C, v = (z - z0) / C, i = u | 0, j = v | 0; if (u < 0) i = 0; if (v < 0) j = 0; if (i > nx - 2) i = nx - 2; if (j > nz - 2) j = nz - 2; u -= i; v -= j; var k = i * nz + j, a = H[k], b = H[k + nz], c = H[k + 1], d = H[k + nz + 1]; if (u >= v) { gn.x = (b - a) / C; gn.z = (d - b) / C; } else { gn.x = (d - c) / C; gn.z = (c - a) / C; } return a + gn.x * C * u + gn.z * C * v; }
  var lt = null, lx = 1e9, lz = 1e9; function ras(ix, iz) { var N = 500, tx = Math.floor(ix / N), tz = Math.floor(iz / N); if (tx !== lx || tz !== lz) { lx = tx; lz = tz; lt = tiles[tx + '_' + tz]; } if (!lt || !lt.ras) return 0; return lt.ras[(iz - tz * N) * N + ix - tx * N]; }
  RX.cell = function (x, z) { return ras(Math.floor(x / 0.5), Math.floor(z / 0.5)); };
  // bordyur: 0.5 m katak markazlari orasida bichiziqli — zinapoya emas, silliq chiqish
  function curb(x, z) { var u = x / 0.5 - 0.5, v = z / 0.5 - 0.5, i = Math.floor(u), j = Math.floor(v); u -= i; v -= j; var f = function (a, b) { var r = ras(a, b); return r === 1 || r === 2 ? 0 : r === 9 ? -0.2 : r === 10 ? -14 : 1; }, a = f(i, j), b = f(i + 1, j), c = f(i, j + 1), d = f(i + 1, j + 1); if (a === b && a === c && a === d) return a * M.curb; return ((a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v) * M.curb; }
  // --- yer osti yo'llari: chuqurlik profili bo'yicha ikkinchi sath. y berilsa — shu balandlikka mos qavat tanlanadi ---
  var TG = null, TC = 12, uo = { y: 0, open: false, gx: 0, gz: 0 }; function tunGrid() { TG = {}; (M.tun || []).forEach(function (t) { for (var i = 1; i < t.c.length; i++) { var a = t.c[i - 1], b = t.c[i], r = t.w / 2 + 0.5; if (Math.abs(a[2]) < 0.02 && Math.abs(b[2]) < 0.02) continue; for (var u = Math.floor((Math.min(a[0], b[0]) - r) / TC); u <= Math.floor((Math.max(a[0], b[0]) + r) / TC); u++) for (var v = Math.floor((Math.min(a[1], b[1]) - r) / TC); v <= Math.floor((Math.max(a[1], b[1]) + r) / TC); v++) (TG[u * 100003 + v] || (TG[u * 100003 + v] = [])).push([a, b, t.w / 2 + 0.3]); } }); }
  // ko'p qavatli yo'l: tunnel (d > 0) va ko'prik (d < 0). qy — so'rovchining balandligi: undan pastdagi eng yuqori sath tanlanadi.
  // qy berilmasa — faqat yerni almashtirgan ochiq joylar (tunnel o'ymasi, yopiq rampa). null = oddiy yer
  function under(x, z, qy, tol) {
    if (!TG) tunGrid(); var l = TG[Math.floor(x / TC) * 100003 + Math.floor(z / TC)]; if (!l) return null;
    var g = ter(x, z), has = false, sy = 0, sb = 1e9, i, open = false, lim = qy === undefined ? 1e9 : qy + (tol || 0.45), top = -1e9, bot = 1e9, oext = false, cin = false;
    for (var pass = 0; pass < 2; pass++) {
      for (i = 0; i < l.length; i++) {
        var a = l[i][0], b = l[i][1], dx = b[0] - a[0], dz = b[1] - a[1], L2 = dx * dx + dz * dz, t = ((x - a[0]) * dx + (z - a[1]) * dz) / L2, L = Math.sqrt(L2), ov = Math.max(0, -t, t - 1) * L; if (ov > (Math.abs(t < 0 ? a[2] : b[2]) > 1 ? l[i][2] : 0.12 * L)) continue;
        var o = Math.abs((x - a[0]) * dz - (z - a[1]) * dx) / L; if (o > l[i][2]) continue; o += ov;
        var tc = Math.max(0, Math.min(1, t)), ya = ter(a[0], a[1]) - a[2], yb = ter(b[0], b[1]) - b[2], y = ya + (yb - ya) * tc, op = !(a[3] && b[3]), inn = ov <= 0.12 * L;
        if (pass === 0) { has = true; if (op) { if (inn) open = true; else oext = true; } else if (inn) cin = true; if (qy === undefined && !op) continue; if (y <= lim && y > top) top = y; if (y < bot) bot = y; continue; }
        if (qy === undefined && !op || Math.abs(y - sy) > 0.8 || o >= sb) continue;
        sb = o; uo.y = y; uo.open = op; uo.gx = (yb - ya) * dx / L2; uo.gz = (yb - ya) * dz / L2;
      }
      if (pass === 0 && oext && !cin) open = true;                 // ochiq qismning burchak davomi yopiq qism ustidagi yerni yo'q qilmasin
      if (!has || qy === undefined && !open) return null;
      if (pass === 0) { if (!open) { if (g <= lim && g > top || g > lim && top < -1e8 && g < bot) return null; } sy = top > -1e8 ? top : bot; }
    }
    return sb < 1e9 ? uo : null;
  }
  RX.under = under;
  G.groundY = function (x, z, y) { var u = under(x, z, y, 1.4); return u ? u.y : ter(x, z) + curb(x, z); };
  // yo'l bo'lagining sathi uchun boshlang'ich balandlik: tunnel — eng past, ko'prik — eng yuqori, oddiy yo'l — yer
  // ko'p qavatli chorrahada qaysi qavat ekani yo'l ID si bo'yicha aniqlanadi
  var DK = null; RX.hint = function (e, x, z) {
    if (!e || !e.t) return ter(x, z) + 0.6; if (e.t === 1) return -999;
    if (!DK) { DK = {}; (M.tun || []).forEach(function (t) { if (t.b) (DK[t.i[0]] || (DK[t.i[0]] = [])).push(t.c); }); }
    var l = DK[e.i], best = 25, y = ter(x, z); if (l) for (var k = 0; k < l.length; k++) for (var c = l[k], i = 1; i < c.length; i++) { var a = c[i - 1], b = c[i], dx = b[0] - a[0], dz = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1))), o = Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t); if (o < best) { best = o; y = ter(a[0], a[1]) - a[2] + (ter(b[0], b[1]) - b[2] - ter(a[0], a[1]) + a[2]) * t; } }
    return y + 0.6;
  };
  RX.ter = ter; RX.fetchTile = function (t) { return fetchTile(t); };

  // --- fizika dunyosi ---
  var SURF = [3, 0, 0, 0, 0, 0, 4, 0, 0, 0, 0];
  G.realPhys = function () {
    var P = G.Phys, W = new P.World('asphalt'); RX.W = W; W.surfaceFn = function (x, z) { return SURF[RX.cell(x, z)] || 0; };
    W.heightFn = function (x, z, h, qy) { var u = under(x, z, qy, 0.45); h.under = false; if (u) { var ul = 1 / Math.sqrt(1 + u.gx * u.gx + u.gz * u.gz); h.nx = -u.gx * ul; h.ny = ul; h.nz = -u.gz * ul; h.under = true; return u.y; } var y = ter(x, z), a = gn.x, b = gn.z, c = curb(x, z); if (c !== 0 && c !== M.curb) { a += (curb(x + 0.1, z) - curb(x - 0.1, z)) * 5; b += (curb(x, z + 0.1) - curb(x, z - 0.1)) * 5; } var l = 1 / Math.sqrt(1 + a * a + b * b); h.nx = -a * l; h.ny = l; h.nz = -b * l; return y + c; };
    Object.keys(tiles).forEach(function (k) { addWalls(tiles[k]); }); poles(W); return W;
  };
  function addWalls(t) { if (!RX.W || t.inW || !t.walls) return; t.inW = true; t.wb = t.walls.map(function (q) { return RX.W.addBox({ x: q[0], y: q[4] + q[5] / 2, z: q[1], hx: q[2] + 0.04, hy: q[5] / 2, hz: 0.12, yaw: q[3], wall: true, tag: 'w' + q[6] }); }); ['chinor', 'terak', 'tut', 'orik', 'archa'].forEach(function (k) { (t.h.props[k] || []).forEach(function (p) { t.wb.push(RX.W.addBox({ x: p[0], y: p[2] + 1.5, z: p[1], hx: 0.2, hy: 1.6, hz: 0.2, wall: true, tag: 'tree' })); }); }); }
  function poles(W) { M.signals.forEach(function (p) { W.addBox({ x: p.x, y: ter(p.x, p.z) + (p.h || 0) + 2, z: p.z, hx: 0.12, hy: 2, hz: 0.12, wall: true, tag: 'pole' }); }); }
  // piyoda, militsiya va urilgan mashinalar uchun ham aynan shu devorlar
  G.resolveCircleVsColliders = function (x, z, r, y) {
    var W = G.Phys.cityWorld(), gy = (y === undefined ? ter(x, z) : y) + 0.5; for (var it = 0; it < 2; it++) { var l = W.cell(x, z); for (var k = 0; k < l.length; k++) { var b = W.boxes[l[k]]; if (!b.wall || b.off || gy > b.y + b.hy || b.y - b.hy > gy + 1.6) continue; var R = b.R, dx = x - b.x, dz = z - b.z, a = R[0] * dx + R[2] * dz, e = R[6] * dx + R[8] * dz, qa = Math.max(-b.hx, Math.min(b.hx, a)), qe = Math.max(-b.hz, Math.min(b.hz, e)), ua = a - qa, ue = e - qe, d2 = ua * ua + ue * ue; if (d2 >= r * r) continue; var L = Math.sqrt(d2), p; if (L > 1e-5) { p = (r - L) / L; } else { ua = 0; ue = e < 0 ? -1 : 1; p = r + b.hz - Math.abs(e); } x += (R[0] * ua + R[6] * ue) * p; z += (R[2] * ua + R[8] * ue) * p; } } return { x: x, z: z }; };

  // --- bo'laklar ---
  function near(x, z, r) { return M.tiles.filter(function (t) { var cx = (t[0] + 0.5) * M.tile, cz = (t[1] + 0.5) * M.tile, dx = Math.max(0, Math.abs(x - cx) - M.tile / 2), dz = Math.max(0, Math.abs(z - cz) - M.tile / 2); return dx * dx + dz * dz < r * r; }); }
  function fetchTile(t) {
    var k = t[0] + '_' + t[1], T = tiles[k]; if (T) return T.p; T = tiles[k] = { k: k, x: (t[0] + 0.5) * M.tile, z: (t[1] + 0.5) * M.tile }; lx = 1e9;
    T.p = gz('assets/map/t_' + k + '.bin?v=' + V, 'arrayBuffer').then(function (b) { var n = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); T.buf = RX.noMesh ? null : b; T.o = 4 + n; T.h = h; T.ras = new Uint8Array(b.slice(T.o + h.ras, T.o + h.ras + 250000)); T.walls = h.walls; lx = 1e9; addWalls(T); if (scene) mq.push(T); }).catch(function (e) { delete tiles[k]; lx = 1e9; throw e; }); return T.p;
  }
  // yo'qotishsiz kodlangan massivlar (tools/mapgen/pack.py): indeks va joylashuv farqlari
  function dIdx(u, c, n) { var out = n > 65535 ? new Uint32Array(c) : new Uint16Array(c), p = 0; for (var i = 0; i < c; i++) { var z = (u[i] | u[c + i] << 8 | u[2 * c + i] << 16 | u[3 * c + i] << 24) >>> 0; p += (z >>> 1) ^ -(z & 1); out[i] = p; } return out; }
  function dPos(u, n) { var out = new Int16Array(n * 3); for (var a = 0; a < 3; a++) for (var i = 0, p = 0, o = a * n; i < n; i++) { p = (p + (u[o + i] | u[3 * n + o + i] << 8)) & 65535; out[i * 3 + a] = p; } return out; }
  function drop() { this.array = null; }                         // videokartaga yuklangach JS nusxasi kerak emas
  function gpu(a) { a.onUpload(drop); return a; }
  // yuklangan bo'laklardagi chiroqlar: tungi dog'lar va eng yaqin yorug'lik uchun
  var lampDirty = false, lampIm = null; function lampSync() {
    lampDirty = false; var L = [], m = new THREE.Matrix4(); for (var k in tiles) if (tiles[k].pt) (tiles[k].h.props.chiroq || []).forEach(function (p) { L.push({ x: p[0] + Math.sin(p[3]) * 1.7, z: p[1] + Math.cos(p[3]) * 1.7, y: p[2] + 6.1 }); }); G.streetLampPositions = L;
    if (!lampIm || lampIm.instanceMatrix.count < L.length) { var geo = lampIm ? lampIm.geometry : new THREE.PlaneGeometry(29, 29).rotateX(-Math.PI / 2); if (lampIm) { scene.remove(lampIm); lampIm.dispose(); } lampIm = new THREE.InstancedMesh(geo, RX.lampMat, Math.max(64, Math.ceil(L.length * 1.3))); lampIm.frustumCulled = false; lampIm.renderOrder = 1; scene.add(lampIm); }
    L.forEach(function (p, i) { m.makeTranslation(p.x, ter(p.x, p.z) + 0.16, p.z); lampIm.setMatrixAt(i, m); }); lampIm.count = L.length; lampIm.instanceMatrix.needsUpdate = true;
  }
  var mq = [];   // tayyor bo'laklar navbati: har kadrda bittasi videokartaga yuklanadi (bir kadrda ko'pi birdan yuklansa o'yin tiqiladi)
  function mesh(T) {
    if (T.g) return; RX.materials(); var g = T.g = new THREE.Group(); g.position.set(T.x, T.h.oy || 0, T.z); g.scale.setScalar(0.01);
    ['G', 'M', 'D'].forEach(function (k) {
      var m = T.h[k]; if (!m) return; var e = new THREE.BufferGeometry(), o = T.o; e.setAttribute('position', gpu(new THREE.BufferAttribute(k === 'G' ? new Int16Array(T.buf, o + m.pos, m.n * 3) : dPos(new Uint8Array(T.buf, o + m.pos, m.n * 6), m.n), 3))); e.setAttribute('aCol', gpu(new THREE.BufferAttribute(new Uint8Array(T.buf, o + m.col, m.n * 4), 4)));
      if (m.nrm !== undefined) { e.setAttribute('aNrm', gpu(new THREE.BufferAttribute(new Int8Array(T.buf, o + m.nrm, m.n * 4), 4))); e.setAttribute('aUv', gpu(new THREE.BufferAttribute(new Int16Array(T.buf, o + m.uv, m.n * 2), 2))); } e.setIndex(gpu(new THREE.BufferAttribute(dIdx(new Uint8Array(T.buf, o + m.idx, m.c * 4), m.c, m.n), 1))); e.computeBoundingSphere();
      var s = new THREE.Mesh(e, k === 'G' ? RX.gm : RX.bm); s.receiveShadow = true; s.castShadow = !G.IS_TOUCH && k === 'M'; g.add(s); T[k] = s;
    });
    g.updateMatrixWorld(true); g.traverse(function (o) { o.matrixAutoUpdate = false; }); scene.add(g); T.buf = null; T.pt = G.propTile(scene, T.h.props, T.x, T.z, M.tile / 2); lampDirty = true;
  }
  var st = 0; RX.stats = function () { var n = 0; for (var k in tiles) if (tiles[k].g) n++; return { loaded: n, total: M.tiles.length }; };
  RX.stream = function (dt, x, z, vx, vz) {   // yo'nalish bo'yicha 2.5 s oldinga qarab yuklaydi (350 km/soatga yetadi)
    var U = RX.uni; U.uNight.value = G.dayNight.night; U.uTime.value += dt; if (RX.skyMesh && G.debug) RX.skyMesh.position.copy(G.debug.camera.position); var s = G.dayNight.sunDir; U.uSunD.value.set(s.x, s.y, s.z); if (scene.background) U.uSky.value.copy(scene.background);
    if (mq.length) { var bi = 0, bd = 1e9; for (var i = mq.length - 1; i >= 0; i--) { if (tiles[mq[i].k] !== mq[i]) { mq.splice(i, 1); continue; } } mq.forEach(function (T, i) { var d = Math.hypot(T.x - x, T.z - z); if (d < bd) { bd = d; bi = i; } }); if (mq.length) mesh(mq.splice(bi, 1)[0]); }
    if (RX.lampMat) RX.lampMat.opacity = G.dayNight.night * 0.9; st -= dt; if (st > 0) return; st = 0.25; if (lampDirty && RX.lampMat) lampSync(); var ax = x + (vx || 0) * 2.5, az = z + (vz || 0) * 2.5;
    near(ax, az, LOAD).concat(near(x, z, LOAD)).forEach(function (t) { fetchTile(t).catch(function () { }); });
    for (var k in tiles) { var T = tiles[k], d = Math.hypot(T.x - x, T.z - z); if (T.D) T.D.visible = d < DET + 125; if (T.g && d > DROP + 180) { scene.remove(T.g); ['G', 'M', 'D'].forEach(function (q) { if (T[q]) T[q].geometry.dispose(); }); if (T.pt) { T.pt.remove(); lampDirty = true; } if (T.wb && RX.W) RX.W.removeBoxes(T.wb); delete tiles[k]; lx = 1e9; } }
  };

  // --- dunyo qurish (js/world.js o'rnida) ---
  G.buildWorld = function (s) {
    scene = s; G.sceneRef = s; RX.materials(); G.pedSegments = []; G.crossings = []; G.landmarks = []; G.lightPoles = []; G.foodShops = []; G.interiorNPCs = []; G.stations = []; G.colliders.length = 0; G.MAP = Math.max.apply(0, M.region.map(function (p) { return Math.max(Math.abs(p[0]), Math.abs(p[1])); })) + 60; G.districts = [{ name: 'Toshkent markazi', x: 0, z: 0, r: 5000 }];
    s.fog.near = 420; s.fog.far = G.IS_TOUCH ? 900 : 1250;
    for (var k in tiles) if (tiles[k].h) mesh(tiles[k]);
    // piyodalar yo'laklari va o'tish joylari
    M.side.forEach(function (c) { for (var i = 1; i < c.length; i++) if (Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]) > 9) G.pedSegments.push({ x1: c[i - 1][0], z1: c[i - 1][1], x2: c[i][0], z2: c[i][1] }); });
    // tunda chiroq nuri: har chiroq ostida yumshoq dog' (bitta chizish)
    var cv = document.createElement('canvas'); cv.width = cv.height = 64; var c = cv.getContext('2d'), gr = c.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,212,150,.62)'); gr.addColorStop(1, 'rgba(255,190,110,0)'); c.fillStyle = gr; c.fillRect(0, 0, 64, 64); RX.lampMat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 });
    var m = new THREE.Matrix4(); lampSync();
    // tunnel chiroqlari: kunduzi ham yoniq (yo'lda yorug' dog' + shiftda chiroq)
    var tl = []; (M.tun || []).forEach(function (t) { var last = -99, s0 = 0; for (var i = 1; i < t.c.length; i++) { var a = t.c[i - 1], b = t.c[i]; s0 += Math.hypot(b[0] - a[0], b[1] - a[1]); if (t.b || !b[3] || s0 - last < 11) continue; last = s0; tl.push([b[0], b[1], ter(b[0], b[1]) - b[2], t.w]); } });
    if (tl.length) { var tp = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: RX.lampMat.map, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0.6, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 }), tl.length), tb = new THREE.InstancedMesh(new THREE.BoxGeometry(1.7, 0.06, 0.3), new THREE.MeshBasicMaterial({ color: 0xfff3d0 }), tl.length); tl.forEach(function (p, i) { m.makeScale(17, 1, 17); m.setPosition(p[0], p[2] + 0.06, p[1]); tp.setMatrixAt(i, m); m.makeTranslation(p[0], ter(p[0], p[1]) - 0.96, p[1]); tb.setMatrixAt(i, m); }); tp.frustumCulled = tb.frustumCulled = false; s.add(tp, tb); }
    var ic = { hotel: 'O' }, y; M.lmp.forEach(function (q) { G.landmarks.push({ x: q[1], z: q[2], name: q[0], r: 55, color: '#c8a24a', id: q[3] }); }); G.landmarks.push({ x: 0, z: 0, name: 'Amir Temur xiyoboni', r: 120, color: '#4d8a42' });
    var mn = {}; M.metro.forEach(function (p) { if (!p[2] || mn[p[2]]) return; mn[p[2]] = 1; G.landmarks.push({ x: p[0], z: p[1], name: 'Metro ' + p[2], r: 16, color: '#1650c8' }); }); Object.keys({}).length;
    G.LANDMARK_ICONS = Object.assign({}, G.LANDMARK_ICONS); G.landmarks.forEach(function (l) { G.LANDMARK_ICONS[l.name] = /^Metro/.test(l.name) ? 'Ⓜ️' : /mehmon/.test(l.name) ? '🏨' : /teatr/.test(l.name) ? '🎭' : /vokzal/.test(l.name) ? '🚉' : /[Ss]tadion/.test(l.name) ? '🏟️' : /muzey/.test(l.name) ? '🏛️' : /kutub/.test(l.name) ? '📚' : /kurant/.test(l.name) ? '🕰️' : /teleminora/.test(l.name) ? '🗼' : /saroy|markaz$|markazi$|madrasa|masjid|maqbara/.test(l.name) ? '🏛️' : /bozor/.test(l.name) ? '🛍️' : /sirk/.test(l.name) ? '🎪' : /palata/.test(l.name) ? '🏛️' : '🌳'; });
    // uzoq yer: butun relyefning yengil nusxasi (yuklanmagan bo'laklar va pilot chegarasidan tashqarisi bo'sh ko'rinmasin)
    function inReg(x, z) { var r = M.region, c = false; for (var i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > z) !== (r[j][1] > z) && x < (r[j][0] - r[i][0]) * (z - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c; }   // hudud ichida chuqurroq: kanal va tunnel o'ymasini yopib qo'ymasin
    (function () { var st = 4, W = Math.floor((nx - 1) / st) + 1, D = Math.floor((nz - 1) / st) + 1, p = [], ix = [], i, j, pad = 1400; for (i = -1; i <= W; i++) for (j = -1; j <= D; j++) { var a = Math.max(0, Math.min(W - 1, i)) * st, b = Math.max(0, Math.min(D - 1, j)) * st; var X = x0 + a * C, Z = z0 + b * C, inn = i >= 0 && i < W && j >= 0 && j < D && inReg(X, Z); p.push(X + (i < 0 ? -pad : i === W ? pad : 0), H[a * nz + b] - (inn ? 9 : 0.9), Z + (j < 0 ? -pad : j === D ? pad : 0)); } var w = D + 2; for (i = 0; i <= W; i++) for (j = 0; j <= D; j++) { var k = i * w + j; ix.push(k, k + 1, k + w + 1, k, k + w + 1, k + w); } var g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.computeVertexNormals(); var m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: 0x7d8460 })); m.matrixAutoUpdate = false; m.frustumCulled = false; s.add(m); })();
    RX.signs(s); RX.initSignals(s); RX.sky(s); G.playerStart = { x: 112, z: 62, h: 0 };
  };
  // ko'cha nomlari: chorrahalarda ko'k lavha (OSM name, o'zbekcha yozuvi o'zgartirilmagan)
  RX.signs = function (s) {
    var by = {}, E = M.edges, put = [], names = [], at = {}; E.forEach(function (e) { if (!e.n) return;[[e.a, 0], [e.b, 1]].forEach(function (q) { (by[q[0]] = by[q[0]] || []).push([e, q[1]]); }); });
    Object.keys(by).forEach(function (n) { var u = {}; by[n].forEach(function (q) { u[q[0].n] = u[q[0].n] || q; }); var K = Object.keys(u); if (K.length < 2) return; K.forEach(function (k) { var e = u[k][0], c = u[k][1] ? e.c.slice().reverse() : e.c, p = c[0], d = 0, i = 1; while (i < c.length - 1 && Math.hypot(c[i][0] - p[0], c[i][1] - p[1]) < 16) i++; var tx = c[i][0] - p[0], tz = c[i][1] - p[1], l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l; var r = Math.min(l, 17), x = p[0] + tx * r - tz * (e.w / 2 + 1.1), z = p[1] + tz * r + tx * (e.w / 2 + 1.1); if (RX.cell(x, z) === 1 || RX.cell(x, z) === 2) return; if (put.some(function (o) { return o.k === k && Math.hypot(o.x - x, o.z - z) < 60; })) return; if (names.indexOf(k) < 0) names.push(k); put.push({ k: k, x: x, z: z, a: Math.atan2(tz, tx) }); }); });
    var cv = document.createElement('canvas'), rows = Math.max(1, Math.ceil(names.length / 4)); cv.width = 2048; cv.height = Math.pow(2, Math.ceil(Math.log2(rows * 48))); var c = cv.getContext('2d'); names.forEach(function (n, j) { var i = j >> 2; c.setTransform(1, 0, 0, 1, (j & 3) * 512, 0); c.fillStyle = '#1c4f9c'; c.fillRect(0, i * 48, 512, 46); c.strokeStyle = '#fff'; c.lineWidth = 3; c.strokeRect(4, i * 48 + 4, 504, 38); c.fillStyle = '#fff'; c.font = 'bold 30px Arial'; c.textAlign = 'center'; c.fillText(n, 256, i * 48 + 34, 480); });
    var pos = [], uv = [], ix = [], pp = []; put.forEach(function (q) { var j = names.indexOf(q.k), i = j >> 2, u0 = (j & 3) / 4, u1 = u0 + 0.25, y = ter(q.x, q.z) + 0.12, dx = Math.cos(q.a) * 0.95, dz = Math.sin(q.a) * 0.95, v1 = 1 - i * 48 / cv.height, v0 = 1 - (i * 48 + 46) / cv.height;[1, -1].forEach(function (f) { var k = pos.length / 3, nx = -Math.sin(q.a) * 0.03 * f, nz = Math.cos(q.a) * 0.03 * f; pos.push(q.x - dx * f + nx, y + 2.45, q.z - dz * f + nz, q.x + dx * f + nx, y + 2.45, q.z + dz * f + nz, q.x + dx * f + nx, y + 2.8, q.z + dz * f + nz, q.x - dx * f + nx, y + 2.8, q.z - dz * f + nz); uv.push(u0, v0, u1, v0, u1, v1, u0, v1); ix.push(k, k + 1, k + 2, k, k + 2, k + 3); }); pp.push([q.x, y, q.z]); });
    var g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix); var t = new THREE.CanvasTexture(cv); t.anisotropy = 8; s.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide }))); var im = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.035, 0.045, 2.9, 6).translate(0, 1.45, 0), new THREE.MeshLambertMaterial({ color: 0x8b9298 }), pp.length), m = new THREE.Matrix4(); pp.forEach(function (p, i) { m.makeTranslation(p[0], p[1], p[2]); im.setMatrixAt(i, m); }); im.frustumCulled = false; s.add(im); RX.signCount = put.length;
  };
  // litsenziya: manbalar har doim ko'rinadi
  (function () { if (!document.body) return; var e = document.createElement('div'); e.id = 'credits'; e.innerHTML = '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a> · <a href="#" class="m">manbalar</a><div><b>Xarita manbalari</b><br>Yo\'l, bino, suv, bog\': © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>, ODbL 1.0.<br>Qo\'shimcha bino konturlari: © OpenStreetMap contributors, Overture Maps Foundation; Microsoft (ODbL).<br>Relyef: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.<br>Hosil qilingan xarita bazasi (assets/map) ham ODbL 1.0 ostida.</div>'; document.body.appendChild(e); e.querySelector('.m').onclick = function (v) { v.preventDefault(); e.classList.toggle('open'); }; var l = document.getElementById('ssMap'); if (l) { l.href = location.pathname; l.textContent = 'Eski xaritaga qaytish'; } })();
  ['initRace', 'updateRace', 'raceInfo', 'initTrain', 'trainPos', 'updateTrain', 'updateHouse', 'salonOffer', 'salonBuy', 'salonSpawnOwned', 'initSalon'].forEach(function (k) { G[k] = null; });
  G.swapInFullCar = function () { };
})();
