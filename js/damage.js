// ============ Mashina shikastlanishi (js/damage.js) ============
// Portlash YO'Q. Urilgan joy haqiqatan pachoqlanadi (uchlar suriladi), bamper va parchalar uchadi,
// og'ir shikastda kapotdan tutun chiqadi, dvigatel va rul zaiflashadi.
window.G = window.G || {};

(function () {
  var scene = null;
  var debris = [];          // tushgan bamperlar (yerga tushadi)
  var MAX_DEBRIS = 30;
  var SCRATCH = new THREE.Color(0x5a544c); // tirnalgan/kirlangan rang

  G.initDamage = function (s) { scene = s; };

  // ---------- BAMPER TUSHIRISH ----------
  function dropBumper(car, which) {
    var key = 'bump' + which;
    var mesh = car.mesh.userData[key];
    if (!mesh || mesh.userData.dropped) return;
    mesh.userData.dropped = true;
    car[key + 'Off'] = true;
    var wp = new THREE.Vector3(); mesh.getWorldPosition(wp);
    var wq = new THREE.Quaternion(); mesh.getWorldQuaternion(wq);
    car.mesh.remove(mesh); // asl havola saqlanadi (repair uchun)
    var d = new THREE.Mesh(mesh.geometry, mesh.material);
    d.position.copy(wp);
    d.quaternion.copy(wq);
    scene.add(d);
    debris.push({ mesh: d, vy: G.rand(1, 2.5), vx: G.rand(-1.5, 1.5), vz: G.rand(-1.5, 1.5),
      spin: G.rand(-4, 4), settled: false });
    if (debris.length > MAX_DEBRIS) {
      var old = debris.shift();
      scene.remove(old.mesh);
    }
    if (G.sfx) G.sfx.thud();
  }

  // ---------- HAQIQIY PACHOQLANISH ----------
  // Urilgan nuqta atrofidagi kuzov uchlari zarba yo'nalishida ichkariga suriladi (chuqurlik — zarba tezligidan),
  // ustiga "g'ijimlanish" shovqini qo'shiladi, normallar shu maydon gradientidan hisoblanadi.
  // Geometriya birinchi zarbada nusxalanadi — boshqa mashinalar o'zgarmaydi.
  var MAX_DEFORMED = 14, deformed = [], _v = new THREE.Vector3(), _d = new THREE.Vector3(), _m = new THREE.Matrix4();
  function bodyMeshes(car) {
    if (car._bodyMeshes && car._bodyFor === car.mesh) return car._bodyMeshes;
    var skip = [], out = [], u = car.mesh.userData; (u.wheels4 || []).forEach(function (w) { skip.push(w.pivot); }); (u.wheelsF || []).forEach(function (w) { skip.push(w); });
    (function walk(o) { if (skip.indexOf(o) >= 0 || /^wheel/.test(o.name) || o === u.bumpF || o === u.bumpR || o.isSprite) return; if (o.isMesh && o.geometry && o.geometry.attributes.position.count > 60) out.push(o); if (o.isLOD) { walk(o.levels[0].object); return; } for (var i = 0; i < o.children.length; i++) walk(o.children[i]); })(car.mesh);
    car._bodyMeshes = out; car._bodyFor = car.mesh; return out;
  }
  function own(m) {   // birinchi zarbada: Float32 nusxa
    if (m.userData.geo0) return; var g0 = m.geometry, g = g0.clone(), n = g0.attributes.position.count;
    ['position', 'normal'].forEach(function (k) { var a = g0.attributes[k]; if (!a) return; var f = new Float32Array(n * 3); for (var i = 0; i < n; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); } g.setAttribute(k, new THREE.BufferAttribute(f, 3)); });
    m.userData.geo0 = g0; m.userData.base = g.attributes.position.array.slice(); m.geometry = g;
  }
  function undent(car) { (car._bodyMeshes || []).forEach(function (m) { if (m.userData.geo0) { m.geometry.dispose(); m.geometry = m.userData.geo0; delete m.userData.geo0; delete m.userData.base; } }); var i = deformed.indexOf(car); if (i >= 0) deformed.splice(i, 1); }
  // x, y, z — dunyodagi nuqta; dx, dz — kuzov ICHIGA yo'nalgan birlik vektor; v — zarba tezligi (m/s)
  function dent(car, x, y, z, dx, dz, v) {
    var depth = Math.min(0.42, (v - 2) * 0.024), rad = Math.min(1.5, 0.55 + v * 0.045), list = bodyMeshes(car); if (depth < 0.012) return;
    if (deformed.indexOf(car) < 0) { deformed.push(car); if (deformed.length > MAX_DEFORMED) { var old = deformed[0]; if (old.phys) { deformed.push(deformed.shift()); old = deformed[0]; } undent(old); } }
    list.forEach(function (m) {
      m.updateWorldMatrix(true, false); _m.copy(m.matrixWorld).invert(); var sc = _d.set(1, 0, 0).transformDirection(_m) && _m.getMaxScaleOnAxis();
      _v.set(x, y, z).applyMatrix4(_m); _d.set(dx, 0, dz).transformDirection(_m);
      own(m); var P = m.geometry.attributes.position.array, N = m.geometry.attributes.normal && m.geometry.attributes.normal.array, B = m.userData.base, R = rad * sc, H = depth * sc, lim = 0.46 * sc, cx = _v.x, cy = _v.y, cz = _v.z, ux = _d.x, uy = _d.y, uz = _d.z, k = 7 / sc;
      for (var i = 0; i < P.length; i += 3) {
        var ax = P[i] - cx, ay = (P[i + 1] - cy) * 0.75, az = P[i + 2] - cz, r2 = ax * ax + ay * ay + az * az; if (r2 > R * R) continue;
        var r = Math.sqrt(r2) / R, f = 1 - r * r, w = f * f, sx = Math.sin(B[i] * k + 1.3), sy = Math.sin(B[i + 1] * k * 1.4), sz = Math.sin(B[i + 2] * k), no = 1 + 0.42 * sx * sy * sz, h = H * w * no;
        P[i] += ux * h; P[i + 1] += uy * h - h * 0.10; P[i + 2] += uz * h;
        var ox = P[i] - B[i], oy = P[i + 1] - B[i + 1], oz = P[i + 2] - B[i + 2], L = Math.sqrt(ox * ox + oy * oy + oz * oz); if (L > lim) { L = lim / L; P[i] = B[i] + ox * L; P[i + 1] = B[i + 1] + oy * L; P[i + 2] = B[i + 2] + oz * L; }
        if (N) {   // n' = n - grad(h) (u·n)
          var c = -4 * H * f / (R * R) * no, q = H * w * 0.42 * k, gx = c * ax + q * Math.cos(B[i] * k + 1.3) * sy * sz, gy = c * ay + q * 1.4 * sx * Math.cos(B[i + 1] * k * 1.4) * sz, gz = c * az + q * sx * sy * Math.cos(B[i + 2] * k), e = ux * N[i] + uy * N[i + 1] + uz * N[i + 2];
          var nx = N[i] - gx * e, ny = N[i + 1] - gy * e, nz = N[i + 2] - gz * e, l = 1 / (Math.sqrt(nx * nx + ny * ny + nz * nz) || 1); N[i] = nx * l; N[i + 1] = ny * l; N[i + 2] = nz * l;
        }
      }
      m.geometry.attributes.position.needsUpdate = true; if (N) m.geometry.attributes.normal.needsUpdate = true;
    });
  }

  // ---------- PARCHALAR: shisha va plastik bo'laklari ----------
  var shards = null, SN = 90, si = 0, sd = [], _q = new THREE.Quaternion(), _e = new THREE.Euler(), _s = new THREE.Vector3(), COLS = [0xcfe6ee, 0xffb347, 0xd8302a, 0x23262b, 0xcfe6ee];
  function burst(x, y, z, vx, vz, n, paint) {
    if (!shards) { shards = new THREE.InstancedMesh(new THREE.TetrahedronGeometry(0.07), new THREE.MeshPhongMaterial({ shininess: 80 }), SN); shards.frustumCulled = false; for (var k = 0; k < SN; k++) { sd.push(null); _m.makeScale(0, 0, 0); shards.setMatrixAt(k, _m); shards.setColorAt(k, SCRATCH); } scene.add(shards); }
    var c = new THREE.Color(); for (var i = 0; i < n; i++) { sd[si] = { x: x, y: y, z: z, vx: vx * 0.35 + G.rand(-3.5, 3.5), vy: G.rand(1, 4.5), vz: vz * 0.35 + G.rand(-3.5, 3.5), a: G.rand(0, 6), w: G.rand(-14, 14), s: G.rand(0.4, 1.5), t: 0 }; c.set(Math.random() < 0.3 && paint ? paint : G.pick(COLS)); shards.setColorAt(si, c); si = (si + 1) % SN; } shards.instanceColor.needsUpdate = true;
  }
  function stepShards(dt) { if (!shards) return; var any = false; for (var i = 0; i < SN; i++) { var p = sd[i]; if (!p) continue; any = true; p.t += dt; var gy = (G.groundY ? G.groundY(p.x, p.z) : 0) + 0.05; if (p.y > gy || p.vy > 0) { p.vy -= 9.8 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.a += p.w * dt; if (p.y < gy) { p.y = gy; p.vy = p.vy < -1.5 ? -p.vy * 0.3 : 0; p.vx *= 0.5; p.vz *= 0.5; p.w *= 0.4; } } var s = p.t > 9 ? 0 : p.s; _m.compose(_v.set(p.x, p.y, p.z), _q.setFromEuler(_e.set(p.a, p.a * 0.7, 0)), _s.set(s, s * 0.35, s)); shards.setMatrixAt(i, _m); if (p.t > 9) sd[i] = null; } if (any) shards.instanceMatrix.needsUpdate = true; }

  function applyDents(car) {
    var dmg = 1 - car.health, bm = car.mesh.userData.bodyMat;
    if (bm) { if (!car._baseCol) car._baseCol = new THREE.Color(car.mesh.userData.color); bm.color.copy(car._baseCol).lerp(SCRATCH, Math.min(0.28, dmg * 0.32)); }
    if (dmg > 0.45) { if (car.dentTilt === undefined) car.dentTilt = G.rand(-0.03, 0.03); car._dentZ = car.dentTilt * Math.min(1, (dmg - 0.45) / 0.5); if (!car.phys) car.mesh.rotation.z = car._dentZ; }
  }

  // ---------- SHIKAST BERISH ----------
  G.damageCar = function (car, amount) { if (!car) return; car.health = Math.max(0.06, car.health - amount); applyDents(car); };
  // zarba: shikast miqdori tezlik kvadratiga yaqin o'sadi (energiya), joyi va yo'nalishi bilan
  G.carImpact = function (car, x, y, z, dx, dz, v, vx, vz) {
    if (!car || v < 2.6) return 0; var now = performance.now(); if (now - (car._hitAt || 0) < 90 && v < (car._hitV || 0) * 1.3) return 0; car._hitAt = now; car._hitV = v;
    var sev = Math.min(0.6, Math.pow(v - 2.2, 1.45) * 0.0075); G.damageCar(car, sev); dent(car, x, y, z, dx, dz, v);
    burst(x, y, z, vx || 0, vz || 0, Math.min(26, Math.round(v * 1.3)), car.mesh.userData.color);
    var ch = Math.cos(car.heading), sh = Math.sin(car.heading), lf = (x - car.x) * ch + (z - car.z) * sh, ls = -(x - car.x) * sh + (z - car.z) * ch, front = lf > car.spec.len * 0.28, rear = lf < -car.spec.len * 0.28;
    if (v > 8.5 && front && !car.bumpFOff) dropBumper(car, 'F'); if (v > 8.5 && rear && !car.bumpROff) dropBumper(car, 'R');
    if (car.phys && G.Phys.settings.damage) { // boshqaruv: old zarba — dvigatel, burchak zarbasi — rul tortishi
      G.Phys.addDamage(car.phys, sev * (front ? 1.7 : 0.6), front ? (Math.abs(ls) > car.spec.wid * 0.18 ? (ls > 0 ? 1 : -1) : 0) : 0);
    } else if (!car.phys) car.stun = Math.max(car.stun || 0, Math.min(6, 1.2 + v * 0.25));   // haydovchi to'xtab qoladi
    return sev;
  };
  // ---------- TIKLASH (trafik qayta joylashganda) ----------
  G.repairCar = function (car) {
    if (car && car.phys) G.Phys.repair(car.phys);
    undent(car); car.stun = 0;
    car.health = 1;
    car.dentTilt = undefined;
    car._dentZ = 0;
    car.mesh.rotation.z = 0;
    ['F', 'R'].forEach(function (w) {
      var mesh = car.mesh.userData['bump' + w];
      if (mesh && mesh.userData.dropped) {
        mesh.userData.dropped = false;
        car.mesh.add(mesh); // asl transformida qaytadi
      }
      car['bump' + w + 'Off'] = false;
    });
    var bm = car.mesh.userData.bodyMat;
    if (bm && car.mesh.userData.color) bm.color.set(car.mesh.userData.color);
  };

  // ---------- HAR KADR: tushgan bamperlar gravitatsiyasi ----------
  var smokeT = 0;
  G.updateDamage = function (dt, px, pz) {
    stepShards(dt); smokeT -= dt;
    if (smokeT <= 0 && G.Phys && G.Phys.puff) { smokeT = 0.09; deformed.forEach(function (c) { if (c.health > 0.42 || Math.abs(c.x - px) + Math.abs(c.z - pz) > 140) return; var f = c.spec.len * 0.36, k = c.health < 0.2 ? 0x2b2b2e : 0x9a9da2; G.Phys.puff(c.x + Math.cos(c.heading) * f, c.mesh.position.y + c.spec.hoodH, c.z + Math.sin(c.heading) * f, G.rand(-0.4, 0.4), 1.5, G.rand(-0.4, 0.4), 0.35, 1.6, 1.3, c.health < 0.2 ? 0.55 : 0.32, k); }); }
    for (var i = 0; i < debris.length; i++) {
      var d = debris[i];
      if (d.settled) continue;
      d.vy -= 12 * dt;
      d.mesh.position.x += d.vx * dt;
      d.mesh.position.y += d.vy * dt;
      d.mesh.position.z += d.vz * dt;
      d.mesh.rotation.x += d.spin * dt;
      var gy = (G.groundY ? G.groundY(d.mesh.position.x, d.mesh.position.z) : 0) + 0.12;
      if (d.mesh.position.y <= gy) {
        d.mesh.position.y = gy;
        d.settled = true;
        d.mesh.rotation.x = Math.PI / 2 * (Math.random() < 0.5 ? 1 : 0);
      }
    }
  };
})();
