// ============ Haqiqiy Toshkent (pilot): assets/map bo'laklarini oqimda yuklash, relyef, to'qnashuv, buyumlar ============
// Hammasi tools/mapgen/build3d.py natijasidan. O'yin ichida hech narsa o'ylab topilmaydi.
(function () {
  var RX = G.RX = G.RX || {}, M = null, scene = null, tiles = {}, V = 10, LOAD = G.IS_TOUCH ? 520 : 950, DROP = G.IS_TOUCH ? 760 : 1250, DET = G.IS_TOUCH ? 110 : 190; G.REAL = true;
  function gz(url, type) { return fetch(url).then(function (r) { if (!r.ok) throw new Error(url + ' ' + r.status); return new Response(r.body.pipeThrough(new DecompressionStream('gzip')))[type](); }); }
  RX.ready = gz('assets/map/map.json.gz?v=' + V, 'json').then(function (j) { M = RX.map = j; prep(); });
  var wmr = G.whenModelsReady; G.whenModelsReady = function (cb) { wmr(function () { RX.ready.then(function () { return Promise.all(near(0, 0, 420).map(fetchTile)); }).then(cb).catch(function (e) { console.error('[xarita]', e); if (G.onLoadError) G.onLoadError(function () { location.reload(); }); }); }); };

  // --- relyef (TIN) va yuza rasteri ---
  var H, C, x0, z0, nx, nz; function prep() { var t = M.ter; H = new Float32Array(t.h.length); for (var i = 0; i < H.length; i++) H[i] = t.h[i] / 1000; C = M.cell; x0 = t.x0; z0 = t.z0; nx = t.nx; nz = t.nz; }
  var gn = { x: 0, z: 0 };
  function ter(x, z) { var u = (x - x0) / C, v = (z - z0) / C, i = u | 0, j = v | 0; if (u < 0) i = 0; if (v < 0) j = 0; if (i > nx - 2) i = nx - 2; if (j > nz - 2) j = nz - 2; u -= i; v -= j; var k = i * nz + j, a = H[k], b = H[k + nz], c = H[k + 1], d = H[k + nz + 1]; if (u >= v) { gn.x = (b - a) / C; gn.z = (d - b) / C; } else { gn.x = (d - c) / C; gn.z = (c - a) / C; } return a + gn.x * C * u + gn.z * C * v; }
  var lt = null, lx = 1e9, lz = 1e9; function ras(ix, iz) { var N = 500, tx = Math.floor(ix / N), tz = Math.floor(iz / N); if (tx !== lx || tz !== lz) { lx = tx; lz = tz; lt = tiles[tx + '_' + tz]; } if (!lt || !lt.ras) return 0; return lt.ras[(iz - tz * N) * N + ix - tx * N]; }
  RX.cell = function (x, z) { return ras(Math.floor(x / 0.5), Math.floor(z / 0.5)); };
  // bordyur: 0.5 m katak markazlari orasida bichiziqli — zinapoya emas, silliq chiqish
  function curb(x, z) { var u = x / 0.5 - 0.5, v = z / 0.5 - 0.5, i = Math.floor(u), j = Math.floor(v); u -= i; v -= j; var f = function (a, b) { var r = ras(a, b); return r === 1 || r === 2 ? 0 : r === 9 ? -0.2 : 1; }, a = f(i, j), b = f(i + 1, j), c = f(i, j + 1), d = f(i + 1, j + 1); if (a === b && a === c && a === d) return a * M.curb; return ((a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v) * M.curb; }
  G.groundY = function (x, z) { return ter(x, z) + curb(x, z); };
  RX.ter = ter; RX.fetchTile = function (t) { return fetchTile(t); };

  // --- fizika dunyosi ---
  var SURF = [3, 0, 0, 0, 0, 0, 4, 0, 0, 0];
  G.realPhys = function () {
    var P = G.Phys, W = new P.World('asphalt'); RX.W = W; W.surfaceFn = function (x, z) { return SURF[RX.cell(x, z)] || 0; };
    W.heightFn = function (x, z, h) { var y = ter(x, z), a = gn.x, b = gn.z, c = curb(x, z); if (c !== 0 && c !== M.curb) { a += (curb(x + 0.1, z) - curb(x - 0.1, z)) * 5; b += (curb(x, z + 0.1) - curb(x, z - 0.1)) * 5; } var l = 1 / Math.sqrt(1 + a * a + b * b); h.nx = -a * l; h.ny = l; h.nz = -b * l; return y + c; };
    Object.keys(tiles).forEach(function (k) { addWalls(tiles[k]); }); trunks(W); return W;
  };
  function addWalls(t) { if (!RX.W || t.inW || !t.walls) return; t.inW = true; t.wb = t.walls.map(function (q) { return RX.W.addBox({ x: q[0], y: q[4] + q[5] / 2, z: q[1], hx: q[2] + 0.04, hy: q[5] / 2, hz: 0.12, yaw: q[3], wall: true, tag: 'w' + q[6] }); }); }
  function trunks(W) { ['chinor', 'terak', 'tut', 'orik', 'archa'].forEach(function (k) { (M.props[k] || []).forEach(function (p) { W.addBox({ x: p[0], y: p[2] + 1.5, z: p[1], hx: 0.2, hy: 1.6, hz: 0.2, wall: true, tag: 'tree' }); }); }); M.signals.forEach(function (p) { W.addBox({ x: p.x, y: ter(p.x, p.z) + 2, z: p.z, hx: 0.12, hy: 2, hz: 0.12, wall: true, tag: 'pole' }); }); }
  // piyoda, militsiya va urilgan mashinalar uchun ham aynan shu devorlar
  G.resolveCircleVsColliders = function (x, z, r) {
    var W = G.Phys.cityWorld(), gy = ter(x, z) + 0.5; for (var it = 0; it < 2; it++) { var l = W.cell(x, z); for (var k = 0; k < l.length; k++) { var b = W.boxes[l[k]]; if (!b.wall || b.off || gy > b.y + b.hy) continue; var R = b.R, dx = x - b.x, dz = z - b.z, a = R[0] * dx + R[2] * dz, e = R[6] * dx + R[8] * dz, qa = Math.max(-b.hx, Math.min(b.hx, a)), qe = Math.max(-b.hz, Math.min(b.hz, e)), ua = a - qa, ue = e - qe, d2 = ua * ua + ue * ue; if (d2 >= r * r) continue; var L = Math.sqrt(d2), p; if (L > 1e-5) { p = (r - L) / L; } else { ua = 0; ue = e < 0 ? -1 : 1; p = r + b.hz - Math.abs(e); } x += (R[0] * ua + R[6] * ue) * p; z += (R[2] * ua + R[8] * ue) * p; } } return { x: x, z: z }; };

  // --- bo'laklar ---
  function near(x, z, r) { return M.tiles.filter(function (t) { var cx = (t[0] + 0.5) * M.tile, cz = (t[1] + 0.5) * M.tile, dx = Math.max(0, Math.abs(x - cx) - M.tile / 2), dz = Math.max(0, Math.abs(z - cz) - M.tile / 2); return dx * dx + dz * dz < r * r; }); }
  function fetchTile(t) {
    var k = t[0] + '_' + t[1], T = tiles[k]; if (T) return T.p; T = tiles[k] = { k: k, x: (t[0] + 0.5) * M.tile, z: (t[1] + 0.5) * M.tile }; lx = 1e9;
    T.p = gz('assets/map/t_' + k + '.bin?v=' + V, 'arrayBuffer').then(function (b) { var n = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); T.buf = b; T.o = 4 + n; T.h = h; T.ras = new Uint8Array(b, T.o + h.ras, 250000); T.walls = h.walls; lx = 1e9; addWalls(T); if (scene) mesh(T); }).catch(function (e) { delete tiles[k]; lx = 1e9; throw e; }); return T.p;
  }
  function mesh(T) {
    if (T.g) return; RX.materials(); var g = T.g = new THREE.Group(); g.position.set(T.x, 0, T.z); g.scale.setScalar(0.01);
    ['G', 'M', 'D'].forEach(function (k) {
      var m = T.h[k]; if (!m) return; var e = new THREE.BufferGeometry(), o = T.o; e.setAttribute('position', new THREE.BufferAttribute(new Int16Array(T.buf, o + m.pos, m.n * 3), 3)); e.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(T.buf, o + m.col, m.n * 4), 4));
      if (m.nrm !== undefined) { e.setAttribute('aNrm', new THREE.BufferAttribute(new Int8Array(T.buf, o + m.nrm, m.n * 4), 4)); e.setAttribute('aUv', new THREE.BufferAttribute(new Int16Array(T.buf, o + m.uv, m.n * 2), 2)); } e.setIndex(new THREE.BufferAttribute(new Uint32Array(T.buf, o + m.idx, m.c), 1)); e.computeBoundingSphere();
      var s = new THREE.Mesh(e, k === 'G' ? RX.gm : RX.bm); s.receiveShadow = true; s.castShadow = !G.IS_TOUCH && k === 'M'; g.add(s); T[k] = s;
    });
    g.updateMatrixWorld(true); g.traverse(function (o) { o.matrixAutoUpdate = false; }); scene.add(g);
  }
  var st = 0; RX.stats = function () { var n = 0; for (var k in tiles) if (tiles[k].g) n++; return { loaded: n, total: M.tiles.length }; };
  RX.stream = function (dt, x, z, vx, vz) {   // yo'nalish bo'yicha 2.5 s oldinga qarab yuklaydi (350 km/soatga yetadi)
    var U = RX.uni; U.uNight.value = G.dayNight.night; U.uTime.value += dt; if (RX.skyMesh && G.debug) RX.skyMesh.position.copy(G.debug.camera.position); var s = G.dayNight.sunDir; U.uSunD.value.set(s.x, s.y, s.z); if (scene.background) U.uSky.value.copy(scene.background);
    if (RX.lampMat) RX.lampMat.opacity = G.dayNight.night * 0.9; st -= dt; if (st > 0) return; st = 0.25; var ax = x + (vx || 0) * 2.5, az = z + (vz || 0) * 2.5;
    near(ax, az, LOAD).concat(near(x, z, LOAD)).forEach(function (t) { fetchTile(t).catch(function () { }); });
    for (var k in tiles) { var T = tiles[k], d = Math.hypot(T.x - x, T.z - z); if (T.D) T.D.visible = d < DET + 125; if (T.g && d > DROP + 180) { scene.remove(T.g); ['G', 'M', 'D'].forEach(function (q) { if (T[q]) T[q].geometry.dispose(); }); (T.wb || []).forEach(function (b) { b.off = true; }); RX.dropped = (RX.dropped || 0) + (T.wb || []).length; delete tiles[k]; lx = 1e9; } }
  };

  // --- dunyo qurish (js/world.js o'rnida) ---
  G.buildWorld = function (s) {
    scene = s; G.sceneRef = s; RX.materials(); G.pedSegments = []; G.crossings = []; G.landmarks = []; G.lightPoles = []; G.foodShops = []; G.interiorNPCs = []; G.stations = []; G.colliders.length = 0; G.MAP = 1300; G.districts = [{ name: 'Toshkent markazi', x: 0, z: 0, r: 5000 }];
    s.fog.near = 420; s.fog.far = G.IS_TOUCH ? 900 : 1250;
    for (var k in tiles) if (tiles[k].h) mesh(tiles[k]);
    var P = M.props, y; Object.keys(P).forEach(function (n) { P[n].forEach(function (p) { if (n === 'metro' || n === 'bekat' || n === 'skameyka') G.prop(n, p[0], p[1], p[3], { y: p[2], s: p[4] }); else G.prop(n, p[0], p[1], p[3], { y: p[2], s: p[4] }); }); }); G.finalizeProps(s);
    // piyodalar yo'laklari va o'tish joylari
    M.side.forEach(function (c) { for (var i = 1; i < c.length; i++) if (Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]) > 9) G.pedSegments.push({ x1: c[i - 1][0], z1: c[i - 1][1], x2: c[i][0], z2: c[i][1] }); });
    G.streetLampPositions = (P.chiroq || []).map(function (p) { return { x: p[0] + Math.sin(p[3]) * 1.7, z: p[1] + Math.cos(p[3]) * 1.7, y: p[2] + 6.1 }; });
    // tunda chiroq nuri: har chiroq ostida yumshoq dog' (bitta chizish)
    var cv = document.createElement('canvas'); cv.width = cv.height = 64; var c = cv.getContext('2d'), gr = c.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,212,150,.62)'); gr.addColorStop(1, 'rgba(255,190,110,0)'); c.fillStyle = gr; c.fillRect(0, 0, 64, 64); RX.lampMat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 });
    var L = G.streetLampPositions, im = new THREE.InstancedMesh(new THREE.PlaneGeometry(29, 29).rotateX(-Math.PI / 2), RX.lampMat, L.length), m = new THREE.Matrix4(); L.forEach(function (p, i) { m.makeTranslation(p.x, ter(p.x, p.z) + 0.16, p.z); im.setMatrixAt(i, m); }); im.frustumCulled = false; im.renderOrder = 1; s.add(im);
    var ic = { hotel: 'O' }, lm = M.lm; M.bld.forEach(function (b) { var q = lm[b.id]; if (!q) return; var x = 0, z = 0; b.r.forEach(function (p) { x += p[0]; z += p[1]; }); G.landmarks.push({ x: x / b.r.length, z: z / b.r.length, name: q.label, r: 55, color: '#c8a24a', id: b.id }); }); G.landmarks.push({ x: 0, z: 0, name: 'Amir Temur xiyoboni', r: 120, color: '#4d8a42' });
    var mn = {}; (P.metro || []).forEach(function (p) { if (mn[p[7]]) return; mn[p[7]] = 1; G.landmarks.push({ x: p[0], z: p[1], name: 'Metro ' + (p[7] || ''), r: 16, color: '#1650c8' }); }); Object.keys({}).length;
    G.LANDMARK_ICONS = Object.assign({}, G.LANDMARK_ICONS); G.landmarks.forEach(function (l) { G.LANDMARK_ICONS[l.name] = /^Metro/.test(l.name) ? 'Ⓜ️' : /mehmon/.test(l.name) ? '🏨' : /teatr/.test(l.name) ? '🎭' : /muzey/.test(l.name) ? '🏛️' : /kutub/.test(l.name) ? '📚' : /kurant/.test(l.name) ? '🕰️' : /saroy/.test(l.name) ? '🏛️' : '🌳'; });
    // uzoq yer: butun relyefning yengil nusxasi (yuklanmagan bo'laklar va pilot chegarasidan tashqarisi bo'sh ko'rinmasin)
    (function () { var st = 4, W = Math.floor((nx - 1) / st) + 1, D = Math.floor((nz - 1) / st) + 1, p = [], ix = [], i, j, pad = 1400; for (i = -1; i <= W; i++) for (j = -1; j <= D; j++) { var a = Math.max(0, Math.min(W - 1, i)) * st, b = Math.max(0, Math.min(D - 1, j)) * st; p.push(x0 + a * C + (i < 0 ? -pad : i === W ? pad : 0), H[a * nz + b] - 0.9, z0 + b * C + (j < 0 ? -pad : j === D ? pad : 0)); } var w = D + 2; for (i = 0; i <= W; i++) for (j = 0; j <= D; j++) { var k = i * w + j; ix.push(k, k + 1, k + w + 1, k, k + w + 1, k + w); } var g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.computeVertexNormals(); var m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: 0x7d8460 })); m.matrixAutoUpdate = false; m.frustumCulled = false; s.add(m); })();
    RX.signs(s); RX.initSignals(s); RX.sky(s); G.playerStart = { x: 112, z: 62, h: 0 };
  };
  // ko'cha nomlari: chorrahalarda ko'k lavha (OSM name, o'zbekcha yozuvi o'zgartirilmagan)
  RX.signs = function (s) {
    var by = {}, E = M.edges, put = [], names = [], at = {}; E.forEach(function (e) { if (!e.n) return;[[e.a, 0], [e.b, 1]].forEach(function (q) { (by[q[0]] = by[q[0]] || []).push([e, q[1]]); }); });
    Object.keys(by).forEach(function (n) { var u = {}; by[n].forEach(function (q) { u[q[0].n] = u[q[0].n] || q; }); var K = Object.keys(u); if (K.length < 2) return; K.forEach(function (k) { var e = u[k][0], c = u[k][1] ? e.c.slice().reverse() : e.c, p = c[0], d = 0, i = 1; while (i < c.length - 1 && Math.hypot(c[i][0] - p[0], c[i][1] - p[1]) < 16) i++; var tx = c[i][0] - p[0], tz = c[i][1] - p[1], l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l; var r = Math.min(l, 17), x = p[0] + tx * r - tz * (e.w / 2 + 1.1), z = p[1] + tz * r + tx * (e.w / 2 + 1.1); if (RX.cell(x, z) === 1 || RX.cell(x, z) === 2) return; if (put.some(function (o) { return o.k === k && Math.hypot(o.x - x, o.z - z) < 60; })) return; if (names.indexOf(k) < 0) names.push(k); put.push({ k: k, x: x, z: z, a: Math.atan2(tz, tx) }); }); });
    var cv = document.createElement('canvas'), rows = Math.max(1, names.length); cv.width = 512; cv.height = Math.pow(2, Math.ceil(Math.log2(rows * 48))); var c = cv.getContext('2d'); names.forEach(function (n, i) { c.fillStyle = '#1c4f9c'; c.fillRect(0, i * 48, 512, 46); c.strokeStyle = '#fff'; c.lineWidth = 3; c.strokeRect(4, i * 48 + 4, 504, 38); c.fillStyle = '#fff'; c.font = 'bold 30px Arial'; c.textAlign = 'center'; c.fillText(n, 256, i * 48 + 34, 480); });
    var pos = [], uv = [], ix = [], pp = []; put.forEach(function (q) { var i = names.indexOf(q.k), y = ter(q.x, q.z) + 0.12, dx = Math.cos(q.a) * 0.95, dz = Math.sin(q.a) * 0.95, v1 = 1 - i * 48 / cv.height, v0 = 1 - (i * 48 + 46) / cv.height;[1, -1].forEach(function (f) { var k = pos.length / 3, nx = -Math.sin(q.a) * 0.03 * f, nz = Math.cos(q.a) * 0.03 * f; pos.push(q.x - dx * f + nx, y + 2.45, q.z - dz * f + nz, q.x + dx * f + nx, y + 2.45, q.z + dz * f + nz, q.x + dx * f + nx, y + 2.8, q.z + dz * f + nz, q.x - dx * f + nx, y + 2.8, q.z - dz * f + nz); uv.push(0, v0, 1, v0, 1, v1, 0, v1); ix.push(k, k + 1, k + 2, k, k + 2, k + 3); }); pp.push([q.x, y, q.z]); });
    var g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix); var t = new THREE.CanvasTexture(cv); t.anisotropy = 8; s.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide }))); var im = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.035, 0.045, 2.9, 6).translate(0, 1.45, 0), new THREE.MeshLambertMaterial({ color: 0x8b9298 }), pp.length), m = new THREE.Matrix4(); pp.forEach(function (p, i) { m.makeTranslation(p[0], p[1], p[2]); im.setMatrixAt(i, m); }); im.frustumCulled = false; s.add(im); RX.signCount = put.length;
  };
  // litsenziya: manbalar har doim ko'rinadi
  (function () { if (!document.body) return; var e = document.createElement('div'); e.id = 'credits'; e.innerHTML = '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a> · <a href="#" class="m">manbalar</a><div><b>Xarita manbalari</b><br>Yo\'l, bino, suv, bog\': © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>, ODbL 1.0.<br>Qo\'shimcha bino konturlari: © OpenStreetMap contributors, Overture Maps Foundation; Microsoft (ODbL).<br>Relyef: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.<br>Hosil qilingan xarita bazasi (assets/map) ham ODbL 1.0 ostida.</div>'; document.body.appendChild(e); e.querySelector('.m').onclick = function (v) { v.preventDefault(); e.classList.toggle('open'); }; var l = document.getElementById('ssMap'); if (l) { l.href = location.pathname; l.textContent = 'Eski xaritaga qaytish'; } })();
  ['initRace', 'updateRace', 'raceInfo', 'initTrain', 'trainPos', 'updateTrain', 'updateHouse', 'salonOffer', 'salonBuy', 'salonSpawnOwned', 'initSalon'].forEach(function (k) { G[k] = null; });
  G.swapInFullCar = function () { };
})();
