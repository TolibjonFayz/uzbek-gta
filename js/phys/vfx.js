// ============ VehicleVFX — shina izi, tutun, chang, tormoz chirog'i, egzoz olovi, tezlik chiziqlari ============
// Hammasi g'ildirak telemetriyasidan: s (sirpanish), fz (yuk), yuza. Xotira oldindan ajratilgan.
(function () {
  var P = G.Phys, scene = null, MAXQ = 900, geo, pos, col, head = 0, last = [null, null, null, null], parts = [], pool = 90, tex, lines = null;
  var DUST = { 2: 0xb9ae9a, 3: 0x9b7a55, 4: 0x8a7d55, 5: 0xd9c08a, 6: 0xf2f6fa };
  function puffTex() { var k = document.createElement('canvas'); k.width = k.height = 64; var x = k.getContext('2d'), g = x.createRadialGradient(32, 32, 2, 32, 32, 31); g.addColorStop(0, 'rgba(255,255,255,.62)'); g.addColorStop(0.55, 'rgba(255,255,255,.26)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(k); }
  function init(s) {
    scene = s; geo = new THREE.BufferGeometry(); pos = new THREE.BufferAttribute(new Float32Array(MAXQ * 12), 3); col = new THREE.BufferAttribute(new Float32Array(MAXQ * 16), 4); pos.setUsage(THREE.DynamicDrawUsage); col.setUsage(THREE.DynamicDrawUsage);
    var idx = new Uint16Array(MAXQ * 6); for (var q = 0; q < MAXQ; q++) { var a = q * 4, o = q * 6; idx[o] = a; idx[o + 1] = a + 1; idx[o + 2] = a + 2; idx[o + 3] = a; idx[o + 4] = a + 2; idx[o + 5] = a + 3; }
    geo.setAttribute('position', pos); geo.setAttribute('color', col); geo.setIndex(new THREE.BufferAttribute(idx, 1));
    var m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 })); m.frustumCulled = false; m.renderOrder = 2; scene.add(m);
    tex = puffTex(); for (var i = 0; i < pool; i++) { var sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0 })); sp.visible = false; scene.add(sp); parts.push({ s: sp, t: 1, life: 1, vx: 0, vy: 0, vz: 0, g: 1, o: 0, z: 1 }); }
  }
  var pi = 0;
  function puff(x, y, z, vx, vy, vz, size, grow, life, op, color, add) { var p = parts[pi]; pi = (pi + 1) % pool; p.t = 0; p.life = life; p.vx = vx; p.vy = vy; p.vz = vz; p.g = grow; p.z = size; p.o = op; var m = p.s.material; m.color.setHex(color); m.blending = add ? THREE.AdditiveBlending : THREE.NormalBlending; p.s.position.set(x, y, z); p.s.scale.setScalar(size); p.s.visible = true; }
  P.puff = puff;
  P.stepParticles = function (dt) { for (var i = 0; i < parts.length; i++) { var p = parts[i]; if (!p.s.visible) continue; p.t += dt; var k = p.t / p.life; if (k >= 1) { p.s.visible = false; continue; } var o = p.s.position; o.x += p.vx * dt; o.y += p.vy * dt; o.z += p.vz * dt; p.vx *= 1 - 1.5 * dt; p.vz *= 1 - 1.5 * dt; p.s.scale.setScalar(p.z + p.g * k); p.s.material.opacity = p.o * (1 - k) * Math.min(1, k * 8); } };
  function mark(l, w, x, y, z, a, hw) {
    var dx = x - l.x, dz = z - l.z, d = Math.sqrt(dx * dx + dz * dz); if (d < 0.001) return; var px = -dz / d * hw, pz = dx / d * hw, A = pos.array, C = col.array, o = head * 12, c = head * 16;
    A[o] = l.x + px; A[o + 1] = l.y; A[o + 2] = l.z + pz; A[o + 3] = l.x - px; A[o + 4] = l.y; A[o + 5] = l.z - pz; A[o + 6] = x - px; A[o + 7] = y; A[o + 8] = z - pz; A[o + 9] = x + px; A[o + 10] = y; A[o + 11] = z + pz;
    for (var i = 0; i < 4; i++) { C[c + i * 4] = C[c + i * 4 + 1] = C[c + i * 4 + 2] = 0.05; C[c + i * 4 + 3] = i < 2 ? l.a : a; } pos.needsUpdate = col.needsUpdate = true; head = (head + 1) % MAXQ;
  }
  // tormoz chiroqlari, egzoz: mashina meshiga bir marta qo'shiladi
  function rig(v, mesh) {
    if (mesh.userData.fxRig) return mesh.userData.fxRig; var d = v.d, r = { br: [], fl: [] }, x = -d.len / 2 - 0.06, y = Math.min(1.05, d.height * 0.5 + 0.06);
    [-1, 1].forEach(function (k) { var b = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: 0xff1a10, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, opacity: 0 })); b.position.set(x, y, k * d.wid * 0.36); b.scale.setScalar(0.62); b.visible = false; mesh.add(b); r.br.push(b);
      var f = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: 0x5aa8ff, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, opacity: 0.95 })); f.position.set(x - 0.1, 0.32, k * d.wid * 0.28); f.visible = false; mesh.add(f); r.fl.push(f); }); r.pop = 0; mesh.userData.fxRig = r; return r;
  }
  P.clearRig = function (mesh) { var r = mesh.userData.fxRig; if (r) { r.br.concat(r.fl).forEach(function (s) { s.visible = false; }); } last = [null, null, null, null]; };
  function speedLines() { var k = document.createElement('canvas'); k.width = 640; k.height = 360; k.id = 'speedLines'; k.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none;opacity:0;z-index:3'; var x = k.getContext('2d'); for (var i = 0; i < 110; i++) { var a = Math.random() * 6.283, r0 = 235 + Math.random() * 90, r1 = r0 + 50 + Math.random() * 130; x.strokeStyle = 'rgba(255,255,255,' + (0.05 + Math.random() * 0.16) + ')'; x.lineWidth = 0.6 + Math.random() * 1.3; x.beginPath(); x.moveTo(320 + Math.cos(a) * r0, 180 + Math.sin(a) * r0 * 0.62); x.lineTo(320 + Math.cos(a) * r1, 180 + Math.sin(a) * r1 * 0.62); x.stroke(); } document.body.appendChild(k); return k; }
  var acc = [0, 0, 0, 0], lop = 0;
  P.VehicleVFX = {
    init: init,
    update: function (v, mesh, dt) {
      if (!scene) return; var d = v.d, f = v.fr, i, w, S, V = v.body.v, r = rig(v, mesh), lift;
      for (i = 0; i < 4; i++) {
        w = v.wheels[i]; S = P.SURFACES[w.surf]; var load = w.fz / d.fzStatic[w.axle], hard = w.surf < 2, slipV = Math.abs(w.om * d.wheelR - w.vx) + Math.abs(w.vy), a = w.grounded ? P.smooth(1.0, 2.6, w.s) * Math.min(1, load * 0.75) * P.smooth(0.8, 3, slipV) : 0; if (!hard && w.grounded) a = Math.max(a * 0.8, P.smooth(4, 16, f.speed) * 0.25);
        if (w.surf === 7) a = 0;
        if (a > 0.04) { lift = P.VFX_Y && w.py < 0.1 ? P.VFX_Y : 0.015; var l = last[i], y = w.py + lift; if (!l) last[i] = { x: w.px, y: y, z: w.pz, a: 0 }; else { var dx = w.px - l.x, dz = w.pz - l.z, D = dx * dx + dz * dz; if (D > 25) last[i] = null; else if (D > 0.16) { mark(l, w, w.px, y, w.pz, a * 0.62, d.wheelW * 0.44); l.x = w.px; l.y = y; l.z = w.pz; l.a = a * 0.62; } } } else last[i] = null;
        acc[i] += dt * (hard ? P.smooth(0.25, 0.9, a) * 17 : a * P.smooth(3, 14, f.speed + slipV) * 20) * (P.VFX_RATE || 1);
        while (acc[i] >= 1) { acc[i] -= 1; var k = 0.10 + Math.random() * 0.12; if (hard) puff(w.px, w.py + 0.18, w.pz, V[0] * k + Math.random() - 0.5, 0.5 + Math.random() * 0.6, V[2] * k + Math.random() - 0.5, 0.5, 1.9 + a * 1.5, 0.85 + a * 0.7, 0.30 + a * 0.34, 0xe8ebf0); else puff(w.px, w.py + 0.15, w.pz, V[0] * k + Math.random() * 1.6 - 0.8, 0.7 + Math.random() * 1.3, V[2] * k + Math.random() * 1.6 - 0.8, 0.35, 1.6, 0.7, 0.42, DUST[w.surf] || 0xaaaaaa); }
      }
      var bk = v.dt.gear !== 0 && v.in.brake > 0.05 || v.in.handbrake > 0.3, nt = v.in.nitro; if (v.popped) { r.pop = 0.07; v.popped = 0; } r.pop -= dt;
      for (i = 0; i < 2; i++) { r.br[i].visible = bk; r.br[i].material.opacity = 0.9; var fl = r.fl[i], on = nt > 0.1 || r.pop > 0; fl.visible = on; if (on) { fl.material.color.setHex(nt > 0.1 ? 0x5aa8ff : 0xff9a3c); fl.scale.setScalar((nt > 0.1 ? 0.45 + nt * 0.35 : 0.4) + Math.random() * 0.2); } }
      var o = (P.smooth(38, 85, f.speed) * 0.45 + nt * 0.35) * (P.CAM.shake > 0 ? 1 : 0.4); if (o > 0.01 && !lines) lines = speedLines(); if (lines && Math.abs(o - lop) > 0.01) { lop = o; lines.style.opacity = o.toFixed(2); }
    },
    sparks: function (x, y, z, nx, nz, vx, vz, n) { for (var i = 0; i < n; i++) puff(x, y - 0.2 + Math.random() * 0.4, z, vx * 0.4 + nx * 3 + Math.random() * 4 - 2, 1 + Math.random() * 3, vz * 0.4 + nz * 3 + Math.random() * 4 - 2, 0.10, 0.02, 0.35, 1, 0xffb347, true); },
    stop: function () { last = [null, null, null, null]; if (lines) { lines.style.opacity = 0; lop = 0; } }
  };
  // tebranish: gamepad va telefon
  var hcd = 0;
  P.haptics = function (v, dt) { hcd -= dt; var h = v.hit.pulse || 0, s = P.smooth(1.2, 2.6, v.slip) * 0.35 + (v.groundedCount && P.SURFACES[v.wheels[2].surf].rough || 0) * Math.min(1, v.fr.speed / 20) * 0.4; v.hit.pulse = 0; if (hcd > 0 && !h) return; hcd = 0.12; var pads = navigator.getGamepads ? navigator.getGamepads() : [], g = null, i; for (i = 0; i < pads.length; i++) if (pads[i] && pads[i].connected) g = pads[i]; if (g && g.vibrationActuator && (s > 0.05 || h)) g.vibrationActuator.playEffect('dual-rumble', { duration: h ? 260 : 130, strongMagnitude: Math.min(1, h), weakMagnitude: Math.min(1, s + h * 0.5) }).catch(function () { }); if (h > 0.15 && G.IS_TOUCH && navigator.vibrate) navigator.vibrate(Math.round(20 + h * 60)); };
})();
