// ============ O'yin <-> yangi fizika: har mashina uchun handling, shahar dunyosi, kiritish, nashr qilish ============
(function () {
  var P = G.Phys, D2 = Math.PI / 180, SET = { assist: 'balanced', drift: 0, shake: 1, manual: false, damage: true, tel: false }, world = null, worldN = -1, tel = null, telEl = null;
  try { var sv = JSON.parse(localStorage.getItem('carSettings') || '{}'); for (var k0 in sv) SET[k0] = sv[k0]; } catch (e) { }
  P.settings = SET; P.CAM.shake = SET.shake;

  // --- mashina -> handling (5 presetdan eng yaqini + o'z o'lchamlari, quvvati, massasi) ---
  var RWD = /BMW M|Mercedes (E|S|Maybach)|DeLorean|Mazda|Damas/, AWD = /Audi (quattro|RS|R8|Q|A8)|G63|X7|Lamborghini|Tahoe|Traverse|Touareg|Tiguan/;
  P.driveType = function (n) { return AWD.test(n) ? 'awd' : RWD.test(n) ? 'rwd' : 'fwd'; };
  var T100 = [[3.5, 21], [4.5, 13.5], [5.5, 11.5], [7, 9.6], [8, 8.6], [9.5, 7.3], [10.5, 6.6], [12, 5.6], [13, 4.9], [14, 4.3], [15, 3.8], [16, 3.4], [19, 2.8]];
  P.handlingFor = function (name, s, wheels) {
    var dt = P.driveType(name), base = /Lamborghini|R8/.test(name) ? 'supercar' : /M8|DeLorean/.test(name) ? 'muscle' : s.type === 'suv' || s.service ? 'suv' : dt === 'fwd' && s.accel < 11 || s.type === 'van' || /AZ-1/.test(name) ? 'compact' : 'sport';
    var h = JSON.parse(JSON.stringify(P.HANDLING[base])), B = P.HANDLING[base]; h.name = name; h.base = base; h.len = s.len; h.wid = s.wid; h.height = s.roofH;
    var xf = s.len / 2 - s.ohF, xr = -(s.len / 2 - s.ohR), tr = s.wid - 0.22, r = s.wheelR;
    if (wheels && wheels.length >= 4) { var F = wheels.filter(function (w) { return w.front; }), R = wheels.filter(function (w) { return !w.front; }), av = function (l, f) { return l.reduce(function (a, w) { return a + f(w); }, 0) / l.length; }; if (F.length && R.length) { xf = av(F, function (w) { return w.x; }); xr = av(R, function (w) { return w.x; }); tr = 2 * av(F, function (w) { return Math.abs(w.z); }); r = av(F, function (w) { return w.y; }); } }
    h.wheelbase = xf - xr; h.overhang = s.len / 2 - xf; h.track = [tr, tr]; h.wheelR = r;
    var exact = B.model === name, vol = s.len * s.wid * s.roofH; h.mass = exact ? B.mass : Math.round(vol * (s.type === 'van' && !s.service ? 95 : 114));
    var t = P.curve(T100, s.accel), e = 0.5 * h.mass * 771.6; if (!exact || base === 'muscle' || base === 'suv') { h.power = Math.round(e / (t * (t < 5 ? 0.45 : t < 8.5 ? 0.47 : 0.42)) / 1000); h.topSpeed = Math.round(s.maxSpeed * 3.6); }
    h.comHeight = B.comHeight * Math.pow(s.roofH / B.height, 0.6); if (s.type === 'van') { h.comHeight = 0.29 * s.roofH; h.muMax = 0.95; } if (s.service) { h.comHeight = 0.30 * s.roofH; h.clearance = 0.32; h.muMax = 0.88; h.rideHz = [1.7, 1.8]; h.arb = [0.3, 0.3]; h.bumpTravel = 0.12; h.steerIn = 3.4; }
    h.frontShare = dt === 'fwd' ? 1 : dt === 'rwd' ? 0 : B.frontShare > 0 ? B.frontShare : 0.4; if (dt === 'awd' && base === 'sport') { h.lsd = [0.25, 0.45]; h.gripDriftBalance = 0.4; } if (dt === 'rwd' && base === 'compact') { h.lsd = [0, 0.2]; h.frontWeight = 0.5; h.gripRear = 1.16; } if (dt === 'fwd') { h.lsd = [0.2, 0]; if (base !== 'compact') h.frontWeight = 0.59; }
    if (base === 'compact' && !exact && s.type !== 'van') h.muMax = 1.02 + Math.max(0, s.accel - 7) * 0.02;
    if (base === 'sport' && s.accel < 12) { h.muMax = 1.18; h.rideHz = [1.6, 1.65]; h.arb = [0.2, 0.12]; h.gripDriftBalance = 0.45; h.bumpTravel = 0.095; }
    P.cityTune(h, name, s, base, dt); P.applySettings(h); return h;
  };
  // shahar uchun qulay sozlash: kuchli tormoz, tez javob beradigan rul; mashinaning boshqarish darajasi
  // grip: yon ilashish, brake: tormoz, steer: rul tezligi, esc: barqarorlik (eng kami), bal: driftga moyillik
  P.LEVELS = {
    oson: { label: 'Oson', stars: 1, grip: 1.50, brake: 1.22, steer: 1.45, esc: 1.0, bal: -0.10 },
    orta: { label: "O'rta", stars: 2, grip: 1.38, brake: 1.20, steer: 1.30, esc: 0.75, bal: 0 },
    qiyin: { label: 'Qiyin', stars: 3, grip: 1.26, brake: 1.18, steer: 1.12, esc: 0.45, bal: 0.10 }
  };
  P.levelFor = function (name, s, base, dt) {
    if (s.service || base === 'muscle' || /Lamborghini|Mazda|quattro/.test(name)) return 'qiyin';
    if (dt === 'rwd' && base === 'sport' || base === 'suv' && s.len > 4.6 || base === 'supercar' || s.type === 'van') return 'orta';
    return 'oson';
  };
  P.cityTune = function (h, name, s, base, dt) {
    var k = P.levelFor(name, s, base, dt), L = P.LEVELS[k]; h.level = k; h.muMax *= L.grip; h.brakeGrip = L.brake; h.brakeG = 3.0; h.steerIn = Math.max(5.2, h.steerIn) * L.steer; h.steerSpeedSlow = 0.62; h.analogRate = 9; h.analogExpo = [1.2, 2.0];   // tezlikda rul og'irroq va silliqroq h.escMin = L.esc; h.gripDriftBalance = Math.max(0, Math.min(1, h.gripDriftBalance + L.bal));
    h.forceHeight = [s.type === 'van' && !s.service ? 0.58 : Math.max(0.30, 1.25 * h.comHeight - 0.35), 0.50];   // ilashish oshgani uchun baland mashina ag'darilmasin, burni haddan tashqari tushmasin
    h.steerCurve = [[0, 36], [50, 28], [100, 18], [200, 9], [300, 5]];
  };
  P.applySettings = function (h) { var a = P.ASSISTS[SET.assist] || P.ASSISTS.balanced, b = P.HANDLING[h.base || 'sport']; for (var k in a) h[k] = a[k]; if (SET.assist !== 'pro' && h.escMin) h.esc = Math.max(h.esc, h.escMin); if (h.bal0 === undefined) { h.bal0 = h.gripDriftBalance; h.gr0 = h.gripRear; } h.gripDriftBalance = Math.max(0, Math.min(1, h.bal0 + SET.drift)); h.gripRear = h.gr0 * (1 - 0.10 * SET.drift); h.driftAuto = !h.level || h.level === 'qiyin' || SET.drift > 0 ? 1 : 0; h.counterSteer = Math.max(0, h.counterSteer + (h.counterSteer > 0 ? 0.2 * SET.drift : 0)); };

  // --- shahar dunyosi: devorlar (G.colliders), trotuar plitalari, yuza turi, sinadigan buyumlar ---
  var paved = {}, PC = 48;
  P.scanPaved = function (scene) {
    var bx = new THREE.Box3(); scene.updateMatrixWorld(true);
    scene.traverse(function (m) { if (!m.isMesh || m.isInstancedMesh || !m.material || Array.isArray(m.material) || !m.material.customProgramCacheKey) return; var k = String(m.material.customProgramCacheKey()); if (!/^ground-(tiles|asphalt)/.test(k)) return; bx.setFromObject(m); var X = bx.max.x - bx.min.x, Z = bx.max.z - bx.min.z; if (X > 420 || Z > 420 || bx.min.y > 0.6) return;
      var z = [bx.min.x, bx.max.x, bx.min.z, bx.max.z]; for (var a = Math.floor(z[0] / PC); a <= Math.floor(z[1] / PC); a++) for (var b = Math.floor(z[2] / PC); b <= Math.floor(z[3] / PC); b++) (paved[a + ',' + b] || (paved[a + ',' + b] = [])).push(z); });
  };
  var cellMemo = { a: 1e9, b: 1e9, l: null };
  function surfaceFn(x, z) {
    var R = G.ROADS, i; for (i = 0; i < R.v.length; i++) if (Math.abs(x - R.v[i].x) < R.v[i].halfW) return 0; for (i = 0; i < R.h.length; i++) if (Math.abs(z - R.h[i].z) < R.h[i].halfW) return 0;
    var a = Math.floor(x / PC), b = Math.floor(z / PC); if (a !== cellMemo.a || b !== cellMemo.b) { cellMemo.a = a; cellMemo.b = b; cellMemo.l = paved[a + ',' + b] || null; } var l = cellMemo.l; if (l) for (i = 0; i < l.length; i++) { var q = l[i]; if (x > q[0] && x < q[1] && z > q[2] && z < q[3]) return 0; } return 4;
  }
  var BREAK = { urna: 14, skameyka: 55, chiroq: 95, buta: 8, stol: 25, rasta: 70, rasta2: 70 }, bgrid = {}, flying = [];
  function build() {
    var W, M = G.MAP + 140, i, c; if (G.REAL) W = G.realPhys(); else { W = new P.World('asphalt'); W.surfaceFn = surfaceFn; W.y0 = 0.03;   // yo'l qatlami balandligi (js/world.js)
    for (i = 0; i < G.colliders.length; i++) { c = G.colliders[i]; W.addWall((c.minX + c.maxX) / 2, (c.minZ + c.maxZ) / 2, (c.maxX - c.minX) / 2, (c.maxZ - c.minZ) / 2, 4, 0, c); }
    [[M, 0, 1, M], [-M, 0, 1, M], [0, M, M, 1], [0, -M, M, 1]].forEach(function (q) { W.addWall(q[0], q[1], q[2], q[3], 6); });
    (G.sidewalks || []).forEach(function (s) { W.addSlab(s[0] - 0.55, s[1] + 0.55, s[2] - 0.55, s[3] + 0.55, 0.24, 0.9); });
    (G.roadPatches || []).forEach(function (s) { W.addSlab(s[0] - 5, s[1] + 5, s[2] - 5, s[3] + 5, 0.1, 5); }); }   // chorraha yamog'i: 0.1 m, silliq chiqish
    bgrid = {}; (G.propItems ? G.propItems(Object.keys(BREAK)) : []).forEach(function (it) { if (G.REAL) { it.wall = null; bput(it); return; } var k = Math.floor(it.x / 16) + ',' + Math.floor(it.z / 16); (bgrid[k] || (bgrid[k] = [])).push(it); var l = W.cell(it.x, it.z); it.wall = null; for (var j = 0; j < l.length; j++) { var b = W.boxes[l[j]]; if (b.wall && b.hx < 1.3 && b.hz < 1.3 && Math.abs(b.x - it.x) < 0.6 && Math.abs(b.z - it.z) < 0.6) it.wall = b; } if (it.wall && !it.broken) it.wall.breakable = true; if (it.wall && it.broken) it.wall.off = true; });
    worldN = G.colliders.length; return W;
  }
  function bput(it) { var k = Math.floor(it.x / 16) + ',' + Math.floor(it.z / 16); (bgrid[k] || (bgrid[k] = [])).push(it); }
  // haqiqiy xarita bo'lagi yuklandi / o'chdi
  P.propSet = function (items, add) { items.forEach(function (it) { if (!BREAK[it.name]) return; if (add) { bput(it); return; } var k = Math.floor(it.x / 16) + ',' + Math.floor(it.z / 16), l = bgrid[k], j = l ? l.indexOf(it) : -1; if (j >= 0) { l.splice(j, 1); if (!l.length) delete bgrid[k]; } }); };
  P.cityWorld = function () { if (!world || worldN !== G.colliders.length) world = build(); return world; };
  // sinadigan buyumlar: massasiga qarab tezlikni oz kamaytiradi, o'zi uchib ketadi
  function breakProps(car, v) {
    var f = v.fr; if (f.speed < 3.5) return; var d = v.d, R = v.body.R, p = v.body.p, gx = Math.floor(p[0] / 16), gz = Math.floor(p[2] / 16), xm = d.axleX[0] + d.overhang - d.len / 2;
    for (var a = gx - 1; a <= gx + 1; a++) for (var b = gz - 1; b <= gz + 1; b++) { var l = bgrid[a + ',' + b]; if (!l) continue; for (var i = 0; i < l.length; i++) { var it = l[i]; if (it.broken) continue; var dx = it.x - p[0], dz = it.z - p[2], lx = dx * R[0] + dz * R[2] - xm, lz = dx * R[6] + dz * R[8], look = f.speed * 0.02 + 0.45; if (Math.abs(lx) > d.len / 2 + look || Math.abs(lz) > d.wid / 2 + 0.35) continue;
      var m = BREAK[it.name]; if (it.name === 'chiroq' && f.speed < 9) continue; it.broken = true; if (it.wall) it.wall.off = true; if (it.wall && it.wall.ref) { it.col = it.wall.ref; it.keep = [it.col.minX, it.col.maxX]; it.col.minX = it.col.maxX = 1e7; }
      var V = v.body.v, k = m / d.mass * 1.1; v.body.applyImpulse(-V[0] * k * d.mass, 0, -V[2] * k * d.mass, 0, 0, 0); G.hideProp(it, true); var g = G.propMesh(it.name); if (g) { it.m0.decompose(g.position, g.quaternion, g.scale); G.sceneRef.add(g); flying.push({ g: g, it: it, vx: V[0] * 0.75 + Math.random() * 2 - 1, vy: 2 + f.speed * 0.10 + Math.random(), vz: V[2] * 0.75 + Math.random() * 2 - 1, sx: Math.random() * 6 - 3, sz: Math.random() * 6 - 3, t: 0 }); }
      if (G.sfx) { if (m > 40) G.sfx.crash(Math.min(5, f.speed * 0.25)); else G.sfx.thud(); } v.hit.pulse = Math.max(v.hit.pulse || 0, Math.min(0.6, m / 120)); if (P.camera) P.camera.kick(Math.min(0.35, m / 250)); } }
  }
  P.stepProps = function (dt, px, pz) { for (var i = flying.length - 1; i >= 0; i--) { var q = flying[i], g = q.g; q.t += dt; if (q.vy || g.position.y > 0.12) { q.vy -= 9.81 * dt; g.position.x += q.vx * dt; g.position.y += q.vy * dt; g.position.z += q.vz * dt; g.rotation.x += q.sx * dt; g.rotation.z += q.sz * dt; if (g.position.y < 0.12 && q.vy < 0) { g.position.y = 0.12; q.vy = q.vy < -2 ? -q.vy * 0.3 : 0; q.vx *= 0.6; q.vz *= 0.6; q.sx *= 0.5; q.sz *= 0.5; } } else { q.vx = q.vz = 0; }
    if (q.t > 25 && Math.hypot(g.position.x - px, g.position.z - pz) > 170) { G.sceneRef.remove(g); flying.splice(i, 1); var it = q.it; it.broken = false; if (it.wall) it.wall.off = false; if (it.keep) { it.col.minX = it.keep[0]; it.col.maxX = it.keep[1]; } G.hideProp(it, false); } } };

  function gy0(x, z, y) { return G.groundY ? G.groundY(x, z, y) : 0; }
  // --- mashinaga minish / tushish ---
  P.attach = function (car) {
    var m = car.mesh, W = P.cityWorld(), h = P.handlingFor(m.userData.name || car.name, car.spec, m.userData.wheels4), v = new P.Vehicle(h, W), hc = { hit: false, t: 0 }, g0 = gy0(car.x, car.z, car.mesh.position.y); car.phys = v; v.car = car; v.off = v.d.axleX[0] + v.d.overhang - v.d.len / 2;
    var gy = W.raycast(car.x, g0 + 1.5, car.z, 0, -1, 0, 3, hc) ? g0 + 1.5 - hc.t : g0; if (!G.REAL && gy < 0.03) gy = 0.03;
    v.reset(car.x - Math.cos(car.heading) * v.off, car.z - Math.sin(car.heading) * v.off, car.heading, 0, 0, 0, gy); if (Math.abs(car.speed) > 1) P.setSpeed(v, car.speed); v.dt.manual = SET.manual;
    if (car.health < 0.98 && SET.damage) v.damage.engine = (1 - car.health) * 0.8;
    (m.userData.wheels4 || []).forEach(function (w) { w.i = (w.front ? 0 : 2) + (w.z > 0 ? 1 : 0); w.pivot.rotation.order = 'YXZ'; w.pivot.traverse(function (o) { o.matrixAutoUpdate = true; }); }); m.matrixAutoUpdate = true; publish(car); return v;
  };
  P.detach = function (car) {
    var v = car.phys; if (!v) return; var m = car.mesh; P.clearRig(m); P.VehicleAudio.stop(); P.VehicleVFX.stop(); m.rotation.order = 'XYZ'; m.position.y = G.REAL ? gy0(car.x, car.z, car.uy !== undefined ? car.uy : car.mesh.position.y) : Math.max(0, v.body.p[1] - v.d.comHeight); if (v.fr.up < 0.7 && !G.REAL) m.position.y = 0; m.rotation.set(0, -car.heading, car._dentZ || 0);
    (m.userData.wheels4 || []).forEach(function (w) { w.pivot.position.y = w.y; w.pivot.rotation.y = 0; }); car.phys = null; if (telEl) telEl.style.display = 'none';
  };
  function publish(car) {
    var v = car.phys, f = v.fr, D = v.dt, p = v.pose, B = v.body, R = B.R, h = P.poseYaw(v); car.heading = h; car.x = p.p[0] + R[0] * v.off; car.z = p.p[2] + R[2] * v.off; car.speed = f.vx; car.lat = f.vz; car.yawRate = f.yaw; car.steer = v.st.angle; car.gear = D.gear; car.rpm = Math.min(1, D.rpm / v.d.rpm[2]); car._ax = f.ax; car._ay = f.ay; car._th = D.shiftT > 0 ? 0.1 : v.in.throttle; car._phys = true;
    car.drifting = Math.abs(f.beta) > 12 * D2 && f.vx > 6 && v.groundedCount > 1; car.wheelspin = v.wheels[0].kappa > 0.3 || v.wheels[2].kappa > 0.3; car.tireNoise = v.slip > 1.3;
    var q = v.pub || (v.pub = {}); q.x = car.x; q.z = car.z; q.s = car.speed; q.l = car.lat; q.h = h;
  }
  P.publish = publish;
  G.physMesh = function (car) {
    var v = car.phys, p = v.pose, m = car.mesh, o = v.off, q = p.q, x = o, y = -v.d.comHeight; m.quaternion.set(q[0], q[1], q[2], q[3]);
    var R0 = 1 - 2 * (q[1] * q[1] + q[2] * q[2]), R1 = 2 * (q[0] * q[1] + q[2] * q[3]), R2 = 2 * (q[0] * q[2] - q[1] * q[3]), R3 = 2 * (q[0] * q[1] - q[2] * q[3]), R4 = 1 - 2 * (q[0] * q[0] + q[2] * q[2]), R5 = 2 * (q[1] * q[2] + q[0] * q[3]);
    m.position.set(p.p[0] + R0 * x + R3 * y, p.p[1] + R1 * x + R4 * y, p.p[2] + R2 * x + R5 * y);
    var W = m.userData.wheels4; if (W) for (var i = 0; i < W.length; i++) { var w = W[i], u = v.wheels[w.i]; w.pivot.position.y = w.y + p.vis[w.i] - v.d.x0[w.i >> 1]; w.pivot.rotation.x = u.ang; w.pivot.rotation.y = w.front ? -u.steer : 0; } else if (m.userData.wheelsF) for (i = 0; i < m.userData.wheelsF.length; i++) m.userData.wheelsF[i].rotation.y = -car.steer;
  };
  P.upright = function (car) { var v = car.phys, s = 0; if (!v) return; var hc = { hit: false, t: 0 }, g0 = gy0(car.x, car.z, car.mesh.position.y), gy = G.REAL ? g0 : v.world.raycast(car.x, 1.5, car.z, 0, -1, 0, 3, hc) ? Math.max(0.03, 1.5 - hc.t) : 0.03; v.reset(v.body.p[0], v.body.p[2], car.heading, 0.15, 0, 0, gy); publish(car); };

  // --- gamepad ---
  function pad() { var l = navigator.getGamepads ? navigator.getGamepads() : [], i; for (i = 0; i < l.length; i++) if (l[i] && l[i].connected && l[i].buttons.length > 7) return l[i]; return null; }
  var pb = {};
  function edge(g, i) { var on = g.buttons[i] && g.buttons[i].pressed, was = pb[i]; pb[i] = on; return on && !was; }

  // slipstream: oldinda 4–18 m da yurayotgan mashina
  function draft(car, v, dt) { var t = 1, f = v.fr, R = v.body.R; if (f.vx > 18) for (var i = 0; i < G.allCars.length; i++) { var c = G.allCars[i]; if (c === car || c.speed < 12) continue; var dx = c.x - car.x, dz = c.z - car.z, a = dx * R[0] + dz * R[2], b = dx * R[6] + dz * R[8]; if (a > 4 && a < 18 && b < 1.4 && b > -1.4) t = Math.min(t, 1 - v.d.slipstream * (1 - (a - 4) / 14 * 0.6)); } v.draft += (t - v.draft) * Math.min(1, dt * 2.5); }

  // inp: { fwd, steer, hb, nitro, noFuel, analog }; qaytaradi: { hit, impact }
  P.drive = function (car, inp, dt) {
    var v = car.phys || P.attach(car), r = v.raw, q = v.pub, B = v.body, R = B.R; if (v.world !== world || worldN !== G.colliders.length) v.world = P.cityWorld();
    // tashqaridan o'zgartirilgan joy/tezlik (mashina-mashina itarishi, teleport) — impuls sifatida qabul qilinadi
    var ex = car.x - q.x, ez = car.z - q.z, es = car.speed - q.s, el = car.lat - q.l, dh = car.heading - q.h; if (ex * ex + ez * ez > 9 || Math.abs(dh) > 0.02) { v.reset(car.x - Math.cos(car.heading) * v.off, car.z - Math.sin(car.heading) * v.off, car.heading, 0, 0, 0, G.REAL ? gy0(car.x, car.z, car.uy !== undefined ? car.uy : car.mesh.position.y) : 0.03); P.setSpeed(v, car.speed); } else { if (ex || ez) { B.p[0] += ex; B.p[2] += ez; v.prevP[0] += ex; v.prevP[2] += ez; } if (es || el) { B.v[0] += R[0] * es + R[6] * el; B.v[2] += R[2] * es + R[8] * el; } }
    r.analog = !!inp.analog; r.steer = inp.analog ? P.stickCurve(inp.steer, v) : inp.steer; r.throttle = Math.max(0, inp.fwd); r.brake = Math.max(0, -inp.fwd); r.handbrake = inp.hb ? 1 : 0; r.nitro = inp.nitro ? 1 : 0;
    var g = pad(); if (g) { var x = g.axes[0] || 0, dz = 0.12; if (Math.abs(x) > dz) { r.steer = (x < 0 ? -1 : 1) * Math.pow((Math.abs(x) - dz) / (1 - dz), 1.6); r.analog = true; } r.throttle = Math.max(r.throttle, g.buttons[7].value); r.brake = Math.max(r.brake, g.buttons[6].value); if (g.buttons[0].pressed) r.handbrake = 1; if (g.buttons[2] && g.buttons[2].pressed) r.nitro = 1; if (edge(g, 5)) r.shift = 1; if (edge(g, 4)) r.shift = -1; if (edge(g, 3)) P.upright(car); }
    if (inp.noFuel) { if (v.dt.gear === 0) r.brake = v.fr.vx < -0.5 ? 0 : r.brake; r.throttle = 0; r.nitro = 0; }
    // nitro bak: 5 s yetadi, sekin to'ladi
    if (car.nitro === undefined) car.nitro = 1; if (car.nitro <= 0.01) v.nLock = true; if (v.nLock && car.nitro > 0.2) v.nLock = false; if (v.nLock) r.nitro = 0; car.nitro = Math.max(0, Math.min(1, car.nitro + (v.in.nitro > 0.1 && r.nitro ? -dt / 5 : dt / 22)));
    v.dt.manual = SET.manual; v.hit.n = 0; v.hit.vn = 0; if (!SET.damage) { v.damage.engine = v.damage.steer = 0; }
    draft(car, v, dt); breakProps(car, v); var t0 = performance.now(); v.update(dt); v.cost = (v.cost || 0) * 0.95 + (performance.now() - t0) * 0.05; publish(car);
    var h = v.hit, out = 0; if (h.n && h.vn > 1.5) { h.pulse = Math.min(1, h.vn / 14); out = h.vn; P.VehicleVFX.sparks(h.x, h.y, h.z, h.nx, h.nz, B.v[0], B.v[2], Math.min(12, 2 + h.vn | 0)); if (P.camera) P.camera.kick(h.vn / (h.glance ? 26 : 12)); }
    else if (h.glance && h.n && v.fr.speed > 8 && Math.random() < 0.3) P.VehicleVFX.sparks(h.x, h.y, h.z, h.nx, h.nz, B.v[0], B.v[2], 1);
    if (v.hullHit > 2.5) { h.pulse = Math.max(h.pulse || 0, Math.min(1, v.hullHit / 10)); if (P.camera) P.camera.kick(v.hullHit / 14); if (G.sfx && !(v.hcd > 0)) { G.sfx.thud(); v.hcd = 0.25; } } v.hcd = (v.hcd || 0) - dt;
    P.VehicleVFX.update(v, car.mesh, dt); P.VehicleAudio.update(v, dt); P.haptics(v, dt);
    if (SET.tel) { if (!telEl) { telEl = document.createElement('canvas'); telEl.width = 372; telEl.height = 372; telEl.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:30;pointer-events:none;border-radius:10px;width:' + (G.IS_TOUCH ? 230 : 372) + 'px'; document.body.appendChild(telEl); tel = new P.Telemetry(telEl); } telEl.style.display = ''; tel.sample(v); tel.draw(v, v.cost.toFixed(3) + ' ms'); } else if (telEl) telEl.style.display = 'none';
    return out;
  };

  // --- sozlamalar oynasi (O tugmasi yoki ⚙) ---
  P.saveSettings = function (car) { try { localStorage.setItem('carSettings', JSON.stringify(SET)); } catch (e) { } P.CAM.shake = SET.shake; if (car && car.phys) { var h = car.phys.data; P.applySettings(h); car.phys.setData(h); car.phys.dt.manual = SET.manual; if (!SET.damage) P.repair(car.phys); } };
  P.settingsPanel = function (getCar) {
    var el = document.getElementById('carSet'); if (el) { el.remove(); return; } el = document.createElement('div'); el.id = 'carSet';
    function row(t, opts, get, set) { var r = document.createElement('div'), s = document.createElement('span'); r.className = 'cs-row'; s.textContent = t; r.appendChild(s); var w = document.createElement('div'); opts.forEach(function (o) { var b = document.createElement('button'); b.textContent = o[0]; b.className = get() === o[1] ? 'on' : ''; b.onclick = function () { set(o[1]); P.saveSettings(getCar()); w.querySelectorAll('button').forEach(function (x) { x.className = ''; }); b.className = 'on'; b.blur(); }; w.appendChild(b); }); r.appendChild(w); el.appendChild(r); }
    var h = document.createElement('div'); h.className = 'cs-h'; h.innerHTML = '<b>Boshqaruv</b>'; var x = document.createElement('button'); x.textContent = '✕'; x.setAttribute('aria-label', 'Yopish'); x.onclick = function () { el.remove(); }; h.appendChild(x); el.appendChild(h);
    row('Yordam', [['Yengil', 'casual'], ["O'rtacha", 'balanced'], ['Pro', 'pro']], function () { return SET.assist; }, function (v) { SET.assist = v; });
    row('Uslub', [['Ilashish', -0.35], ["O'rtacha", 0], ['Drift', 0.35]], function () { return SET.drift; }, function (v) { SET.drift = v; });
    if (!G.IS_TOUCH) row('Uzatma', [['Avtomat', false], ["Qo'lda (Q / C)", true]], function () { return SET.manual; }, function (v) { SET.manual = v; });
    row('Kamera titrashi', [["To'liq", 1], ['Kam', 0.35], ["Yo'q", 0]], function () { return SET.shake; }, function (v) { SET.shake = v; });
    row("Shikast ta'siri", [['Bor', true], ["Yo'q", false]], function () { return SET.damage; }, function (v) { SET.damage = v; });
    row('Telemetriya', [["O'chiq", false], ['Yoniq', true]], function () { return SET.tel; }, function (v) { SET.tel = v; });
    document.body.appendChild(el);
  };
})();
