// ============ Poligon sahifasi (track.html): sinov, telemetriya, jonli sozlash ============
(function () {
  var P = G.Phys, T = P.TRACK, $ = function (i) { return document.getElementById(i); }, KEY = 'physHandling';
  var world = P.buildTestTrack(), names = Object.keys(P.HANDLING), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(55, 1, 0.1, 2500);
  var R = new THREE.WebGLRenderer({ canvas: $('c'), antialias: true }); R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.outputEncoding = THREE.sRGBEncoding; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  scene.background = new THREE.Color(0xa9bfd2); scene.fog = new THREE.Fog(0xa9bfd2, 200, 900);
  scene.add(new THREE.HemisphereLight(0xe8f1ff, 0x6b665c, 0.75)); var sun = new THREE.DirectionalLight(0xfff2dc, 1.0); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); var sc = sun.shadow.camera; sc.left = sc.bottom = -16; sc.right = sc.top = 16; sc.far = 80; sun.shadow.bias = -0.0006; scene.add(sun, sun.target);

  // --- ko'rinish: yer to'ri, qutilar, yuzalar ---
  function gridTex() { var k = document.createElement('canvas'); k.width = k.height = 512; var x = k.getContext('2d'); x.fillStyle = '#5a5e63'; x.fillRect(0, 0, 512, 512); for (var i = 0; i < 9000; i++) { x.fillStyle = Math.random() < 0.5 ? 'rgba(255,255,255,.045)' : 'rgba(0,0,0,.06)'; x.fillRect(Math.random() * 512, Math.random() * 512, 2, 2); } x.strokeStyle = 'rgba(255,255,255,.10)'; x.lineWidth = 1; for (i = 0; i <= 10; i++) { var q = i * 51.2; x.beginPath(); x.moveTo(q, 0); x.lineTo(q, 512); x.moveTo(0, q); x.lineTo(512, q); x.stroke(); } x.strokeStyle = 'rgba(255,255,255,.38)'; x.lineWidth = 3; x.strokeRect(0, 0, 512, 512); var t = new THREE.CanvasTexture(k); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.encoding = THREE.sRGBEncoding; return t; }
  var tex = gridTex(); tex.repeat.set(240, 240);
  var gr = new THREE.Mesh(new THREE.PlaneGeometry(2400, 2400), new THREE.MeshLambertMaterial({ map: tex })); gr.rotation.x = -Math.PI / 2; gr.receiveShadow = true; scene.add(gr);
  var CT = { curb: 0xd9d4c7, ramp: 0xd98b4a, slope: 0x7f97ab, wall: 0xb9564c };
  world.boxes.forEach(function (b) { var m = new THREE.Mesh(new THREE.BoxGeometry(b.hx * 2, b.hy * 2, b.hz * 2), new THREE.MeshLambertMaterial({ color: CT[b.tag] || 0x999999 })); m.position.set(b.x, b.y, b.z); m.quaternion.set(b.q[0], b.q[1], b.q[2], b.q[3]); m.castShadow = m.receiveShadow = true; scene.add(m); });
  function flat(geo, color, x, z, y) { var m = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: color })); m.rotation.x = -Math.PI / 2; m.position.set(x, y || 0.008, z); m.receiveShadow = true; scene.add(m); }
  P.SURFACES.forEach(function (s, i) { flat(new THREE.PlaneGeometry(T.strip.len, T.strip.w), s.color, T.strip.x + (i + 0.5) * T.strip.len, T.strip.z); });
  flat(new THREE.RingGeometry(T.circle.r - 0.12, T.circle.r + 0.12, 160), 0xffffff, T.circle.x, T.circle.z);
  flat(new THREE.PlaneGeometry(T.straight.len, 0.2), 0xffffff, T.straight.len / 2, -5); flat(new THREE.PlaneGeometry(T.straight.len, 0.2), 0xffffff, T.straight.len / 2, 5);
  var cone = new THREE.ConeGeometry(0.18, 0.5, 14), cmat = new THREE.MeshLambertMaterial({ color: 0xff7a2f });
  for (var i = 0; i < T.slalom.n; i++) { var cn = new THREE.Mesh(cone, cmat); cn.position.set(T.slalom.x + i * T.slalom.step, 0.25, T.slalom.z); cn.castShadow = true; scene.add(cn); }

  // --- mashina ---
  var data = {}, cur = 0, veh = null, group = null, w4 = [], tel = new P.Telemetry($('tel')), lines = new P.DebugLines(scene), ready = false;
  var saved = {}; try { saved = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { }
  names.forEach(function (n) { data[n] = JSON.parse(JSON.stringify(P.HANDLING[n])); for (var k in P.HANDLING_COMMON) data[n][k] = P.HANDLING_COMMON[k]; for (k in saved[n] || {}) data[n][k] = saved[n][k]; });
  var COLORS = ['#c23b2e', '#2456a8', '#e08a1e', '#f2c21a', '#2f4a3a'];
  function pick(n) {
    cur = n; var d = data[names[n]]; if (group) scene.remove(group); group = new THREE.Group(); scene.add(group);
    veh = new P.Vehicle(d, world); var D = veh.d, mesh = G.kenneyCarMesh(d.model, COLORS[n]); group.userData.mesh = mesh;
    mesh.position.set(D.axleX[0] + D.overhang - D.len / 2, -D.comHeight, 0); group.add(mesh); w4 = mesh.userData.wheels4 || [];
    w4.forEach(function (w) { w.i = (w.front ? 0 : 2) + (w.z > 0 ? 1 : 0); w.pivot.rotation.order = 'YXZ'; });
    build(); toStart(); ui();
  }
  function shiftMesh() { var D = veh.d; group.userData.mesh.position.set(D.axleX[0] + D.overhang - D.len / 2, -D.comHeight, 0); }
  function toStart() { place(0, 0, 0); }
  function place(x, z, v, lift, pitch, roll, side) { mode = null; veh.reset(x, z, 0, lift || 0, pitch, roll); if (v) P.setSpeed(veh, v); chase = false; veh.ext.fill(0); yaw = 0.55; if (side) yaw = side; }

  // --- tayyor sinovlar (reset + boshlang'ich tezlik; keyin faqat fizika) ---
  var mode = null, SCN = [
    ['1 m tashlash', function () { place(0, 0, 0, 1); }],
    ['Bordyur 8 sm', function () { place(T.curbs.x[0] - 11, T.curbs.z, 11.1); }], ['16 sm', function () { place(T.curbs.x[2] - 10, T.curbs.z, 11.1); }], ['24 sm', function () { place(T.curbs.x[3] - 10, T.curbs.z, 11.1); }],
    ['Bir tomoni bordyurda', function () { place(T.curbs.x[1] - 11, T.curbs.z + 5.3, 8); }],
    ['Rampa 90 km/soat', function () { place(T.ramp.x - 25, T.ramp.z, 25); }],
    ['Yon kuch 0,8 g', function () { place(0, 0, 0); mode = 'side'; yaw = 0; }], ['Tormoz 0,9 g', function () { place(0, 0, 0); mode = 'brake'; yaw = Math.PI / 2; }],
    ['Qiyalik 15°', function () { place(T.slope.x - 14, T.slope.z, 9); }], ['Devor 20°', function () { place(T.wall.x - 95, T.wall.z + 6, 45); chase = true; }], ["Yuzalar yo'lagi", function () { place(T.strip.x - 15, T.strip.z, 22); chase = true; }], ['Slalom', function () { place(T.slalom.x - 40, T.slalom.z - 2, 18); chase = true; }], ["Doira", function () { place(T.circle.x, T.circle.z - T.circle.r, 16); chase = true; }],
    ["Tomga ag'darish", function () { place(0, 0, 0, 0.6, 0.1, 2.9); }]
  ];
  // --- panel ---
  var FIELDS = [['gripDriftBalance', null, 'Ilashish ↔ Drift', 0, 1, 0.05], ['muMax', null, 'Shina ilashishi', 0.4, 2, 0.05], ['gripRear', null, 'Orqa ilashish', 0.7, 1.3, 0.01], ['muSlide', null, 'Sirpanishdagi ulush', 0.6, 1, 0.01], ['steerIn', null, 'Rul tezligi', 2, 12, 0.1], ['counterSteer', null, 'Qarshi rul yordami', 0, 1, 0.05], ['driftCap', null, 'Drift yordami kuchi', 0, 12, 0.5], ['power', null, 'Quvvat, kVt', 40, 900, 5], ['topSpeed', null, 'Maks. tezlik, km/soat', 120, 400, 5], ['frontShare', null, 'Old yuritma ulushi', 0, 1, 0.05], ['brakeG', null, 'Tormoz, g', 0.6, 2.5, 0.05], ['esc', null, 'ESC', 0, 1, 0.1], ['tc', null, 'TC', 0, 1, 0.1], ['abs', null, 'ABS', 0, 1, 1], ['rideHz', 0, 'Podveska old, Hz', 0.8, 4, 0.05], ['rideHz', 1, 'Podveska orqa, Hz', 0.8, 4, 0.05], ['dampBump', null, "So'ndirish: siqilish ζ", 0, 1, 0.01], ['dampRebound', null, "So'ndirish: ochilish ζ", 0, 1.2, 0.01], ['bumpTravel', null, "Yo'l (yuqoriga), m", 0.03, 0.25, 0.005], ['bumpStopRate', null, 'Tirak bikrligi', 2, 40, 1], ['arb', 0, 'Stabilizator old', 0, 1, 0.01], ['arb', 1, 'Stabilizator orqa', 0, 1, 0.01], ['comHeight', null, "Og'irlik markazi, m", 0.25, 1, 0.01], ['frontWeight', null, 'Old yuk ulushi', 0.35, 0.68, 0.01], ['mass', null, 'Massa, kg', 700, 3500, 10], ['inertia', 0, 'Inertsiya: qiyshayish', 0.5, 2, 0.05], ['inertia', 1, 'Inertsiya: burilish', 0.5, 2, 0.05], ['inertia', 2, "Inertsiya: sho'ng'ish", 0.5, 2, 0.05]];
  function build() {
    var d = data[names[cur]], el = $('tune'); el.innerHTML = '<strong>' + d.name + ' — sozlash</strong>';
    FIELDS.forEach(function (f) {
      var get = function () { return f[1] === null ? d[f[0]] : d[f[0]][f[1]]; }, l = document.createElement('label'), dg = f[5] < 0.01 ? 3 : f[5] < 1 ? 2 : 0;
      l.innerHTML = '<span>' + f[2] + '</span><b>' + get().toFixed(dg) + '</b><input type="range" min="' + f[3] + '" max="' + f[4] + '" step="' + f[5] + '" value="' + get() + '">';
      l.querySelector('input').oninput = function () { var v = +this.value; if (f[1] === null) d[f[0]] = v; else d[f[0]][f[1]] = v; l.querySelector('b').textContent = v.toFixed(dg); veh.setData(d); shiftMesh(); };
      el.appendChild(l);
    });
    var row = document.createElement('div'); row.style.cssText = 'display:flex;gap:6px;margin-top:8px;flex-wrap:wrap'; el.appendChild(row);
    btn(row, 'Saqlash', function () { saved[names[cur]] = d; try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) { } this.textContent = 'Saqlandi'; });
    btn(row, 'Fayl (JSON)', function () { var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })); a.download = 'handling.json'; a.click(); });
    btn(row, 'Asliga', function () { delete saved[names[cur]]; try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) { } var n = names[cur], s = JSON.parse(JSON.stringify(P.HANDLING[n])); for (var k in P.HANDLING_COMMON) s[k] = P.HANDLING_COMMON[k]; data[n] = s; pick(cur); });
  }
  function btn(p, t, f, on) { var b = document.createElement('button'); b.textContent = t; b.onclick = f; if (on) b.className = 'on'; p.appendChild(b); return b; }
  function sep(p) { var s = document.createElement('i'); s.className = 'sep'; p.appendChild(s); }
  var slow = 1, vec = true, showTel = true;
  function ui() {
    var b = $('bar'); b.innerHTML = '';
    names.forEach(function (n, i) { btn(b, data[n].name, function () { pick(i); }, i === cur); }); sep(b);
    SCN.forEach(function (s) { btn(b, s[0], s[1]); }); sep(b);
    btn(b, 'Sekin ×0,2', function () { slow = slow === 1 ? 0.2 : 1; ui(); }, slow !== 1); btn(b, 'Vektorlar (V)', function () { vec = !vec; ui(); }, vec); btn(b, 'Telemetriya (T)', tog, showTel); btn(b, 'Qaytarish (R)', toStart);
    var k = document.createElement('span'); k.className = 'k'; k.textContent = "W/S/A/D haydash · Space drift · Shift nitro · sichqoncha kamera"; b.appendChild(k); size();
  }
  function tog() { showTel = !showTel; $('tel').style.display = showTel ? '' : 'none'; $('tune').style.display = showTel ? '' : 'none'; ui(); }

  // --- kiritish va kamera ---
  var snd = false, keys = {}, yaw = 0.55, chase = false, pit = 0.24, dist = 7.5, drag = null;
  addEventListener('keydown', function (e) { if (e.code === 'Space') e.preventDefault(); if (e.repeat) return; if (G.unlockAudio && !snd) { snd = true; G.unlockAudio(); G.engineSound.start(); } keys[e.code] = 1; if (!ready) return; if (e.code === 'KeyR') toStart(); if (e.code === 'KeyV') { vec = !vec; ui(); } if (e.code === 'KeyT') tog(); var n = e.code.match(/^Digit([1-5])$/); if (n) pick(+n[1] - 1); });
  addEventListener('keyup', function (e) { keys[e.code] = 0; }); addEventListener('blur', function () { keys = {}; });
  $('c').addEventListener('pointerdown', function (e) { drag = [e.clientX, e.clientY]; this.setPointerCapture(e.pointerId); });
  $('c').addEventListener('pointermove', function (e) { if (!drag) return; yaw += (e.clientX - drag[0]) * 0.006; pit = G.clamp(pit + (e.clientY - drag[1]) * 0.004, 0.02, 1.4); drag = [e.clientX, e.clientY]; });
  $('c').addEventListener('pointerup', function () { drag = null; }); $('c').addEventListener('wheel', function (e) { dist = G.clamp(dist * (1 + e.deltaY * 0.001), 3, 60); }, { passive: true });
  function size() { R.setSize(innerWidth, innerHeight, false); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); $('tune').style.bottom = $('bar').offsetHeight + 24 + 'px'; } addEventListener('resize', size); size();

  function forces() {
    var B = veh.body, M = B.R, m = veh.d.mass * P.CONST.gravity, e = veh.ext, r = veh.raw; e[0] = e[1] = e[2] = 0;
    var gas = keys.KeyW || keys.ArrowUp ? 1 : 0, br = keys.KeyS || keys.ArrowDown ? 1 : 0, st = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0);
    if (gas || br || st) { chase = true; mode = null; veh.d.muMax = data[names[cur]].muMax; }
    r.throttle = gas; r.brake = br; r.steer = st; r.handbrake = keys.Space ? 1 : 0; r.nitro = keys.ShiftLeft || keys.ShiftRight ? 1 : 0;
    if (mode === 'side' || mode === 'brake') { // stend: shina o'rniga kuch qo'yiladi, siljish ushlab turiladi
      veh.d.muMax = 0; veh.extAtGround = true; var k = Math.min(1, veh.time - t0(mode)), f = 0, s = 0; if (mode === 'side') s = -0.8 * k; else f = -0.9 * k; B.v[0] = B.v[2] = 0; B.w[1] = 0; e[0] = (M[0] * f + M[6] * s) * m; e[2] = (M[2] * f + M[8] * s) * m;
    } else veh.d.muMax = data[names[cur]].muMax;
  }
  var tm = {}; function t0(m) { if (tm.m !== m || tm.v !== veh) { tm.m = m; tm.v = veh; tm.t = veh.time; } return tm.t; }

  function draw() {
    var p = veh.pose; group.position.set(p.p[0], p.p[1], p.p[2]); group.quaternion.set(p.q[0], p.q[1], p.q[2], p.q[3]);
    w4.forEach(function (w) { w.pivot.position.y = veh.d.wheelR + p.vis[w.i] - veh.d.x0[w.i >> 1]; w.pivot.rotation.x = veh.wheels[w.i].ang; w.pivot.rotation.y = w.front ? -veh.wheels[w.i].steer : 0; });
    lines.mesh.visible = vec; if (vec) lines.update(veh);
    if (chase && !drag) { vcam.update(veh, frameDt); sun.position.set(p.p[0] + 14, 34, p.p[2] + 18); sun.target.position.set(p.p[0], 0, p.p[2]); R.render(scene, cam); return; }
    if (cam.fov !== 55) { cam.fov = 55; cam.updateProjectionMatrix(); }
    var tx = p.p[0], ty = p.p[1] + 0.2, tz = p.p[2];
    cam.position.set(tx - Math.cos(yaw) * Math.cos(pit) * dist, Math.max(0.3, ty + Math.sin(pit) * dist), tz + Math.sin(yaw) * Math.cos(pit) * dist); cam.lookAt(tx, ty, tz);
    sun.position.set(tx + 14, 34, tz + 18); sun.target.position.set(tx, 0, tz); R.render(scene, cam);
  }
  var frameDt = 1 / 60, vcam = new P.VehicleCamera(cam); P.VehicleVFX.init(scene);
  var last = 0, ms = 0, fr = 0;
  function sim(dt) {
    if (!mode) tm.m = null; forces(); var a = performance.now(), n = veh.update(dt * slow); ms += ((performance.now() - a) - ms) * 0.05;
    frameDt = dt * slow; P.VehicleVFX.update(veh, group.userData.mesh, frameDt); P.stepParticles(frameDt); if (G.audioGraph && G.audioGraph()) { P.VehicleAudio.update(veh, dt); G.engineSound.update(veh.fr.speed / (veh.d.topSpeed / 3.6), veh.in.throttle, veh.dt.rpm / veh.d.rpm[2]); }
    if (veh.hit.n && veh.hit.vn > 1.5) { vcam.kick(veh.hit.vn / 14); if (veh.hit.vn > 4 && G.sfx) G.sfx.crash(veh.hit.vn); } veh.hit.n = 0; veh.hit.vn = 0;
    if (n) tel.sample(veh); if (showTel && (fr++ & 1) === 0) tel.draw(veh, ms.toFixed(3) + ' ms');
  }
  function frame(t) { requestAnimationFrame(frame); var dt = Math.min(0.1, (t - last) / 1000 || 0); last = t; sim(dt); draw(); }
  G.trackDebug = { step: function (s) { for (var k = 0, n = Math.round(s * 60); k < n; k++) sim(1 / 60); draw(); }, pick: pick, scn: function (i) { SCN[i][1](); }, veh: function () { return veh; }, cam: function (y, q, r) { yaw = y; pit = q; dist = r; }, w4: function () { return w4; }, info: R.info, freeze: function (v) { slow = v ? 0 : 1; } };
  G.onLoadProgress = function (p) { if ($('load')) $('load').textContent = 'Yuklanmoqda… ' + Math.round(p) + '%'; };
  G.onLoadError = function (again) { $('load').innerHTML = '<button>Yuklanmadi — qayta urinish</button>'; $('load').firstChild.onclick = again; };
  G.whenModelsReady(function () { $('load').remove(); ready = true; pick(1); requestAnimationFrame(frame); });
})();
