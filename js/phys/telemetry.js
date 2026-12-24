// ============ Telemetriya: jonli panel, grafik, nur va kuch vektorlari ============
// Faqat o'qiydi — fizikaga ta'sir qilmaydi. Boshqa modullar (ovoz, effekt, kamera) ham shu holatdan oladi.
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, WN = ['OCh', "OO'", 'ORCh', "ORO'"], COL = ['#ff8a5c', '#ffd166', '#5cc8ff', '#7ee08a'];

  P.Telemetry = function (canvas) {
    var c = canvas.getContext('2d'), W = canvas.width, H = canvas.height, N = 300, buf = [], bi = 0, i;
    for (i = 0; i < 5; i++) buf.push(new Float32Array(N));
    this.sample = function (v) { for (var k = 0; k < 4; k++) buf[k][bi] = v.wheels[k].fz / v.d.fzStatic[v.wheels[k].axle]; buf[4][bi] = v.body.p[1] - v.d.comHeight; bi = (bi + 1) % N; };
    this.draw = function (v, extra) {
      var d = v.d, b = v.body, D = 180 / Math.PI, y = 20, k, w;
      c.clearRect(0, 0, W, H); c.fillStyle = 'rgba(12,16,24,0.82)'; c.fillRect(0, 0, W, H);
      c.font = '600 14px system-ui'; c.fillStyle = '#fff'; c.fillText(d.name, 12, y);
      c.font = '11.5px ui-monospace, Consolas, monospace'; c.fillStyle = '#b9c4d6';
      c.textAlign = 'right'; c.fillText(extra, W - 12, y); c.textAlign = 'left'; y += 20;
      c.fillText('tezlik ' + (v.speed() * 3.6).toFixed(0).padStart(3) + ' km/s   vy ' + b.v[1].toFixed(2).padStart(5) + ' m/s', 12, y); y += 16;
      c.fillText("sho'ng'ish " + (v.pitch() * D).toFixed(1).padStart(5) + '°   qiyshayish ' + (v.roll() * D).toFixed(1).padStart(5) + '°', 12, y); y += 16;
      var t = v.dt, s = v.drift, as = (t.absOn ? 'ABS ' : '') + (t.tcOn ? 'TC ' : '') + (v.escOn ? 'ESC ' : '') + (v.in.nitro > 0.05 ? 'NITRO ' : '') + (v.landT > 0 ? "QO'NISH" : '');
      c.fillText('burilish ' + (v.fr.yaw * D).toFixed(0).padStart(4) + '°/s   ' + (t.gear || 'R') + '-uzatma ' + t.rpm.toFixed(0).padStart(5) + ' ayl/daq', 12, y); y += 16;
      if (s) { c.fillStyle = s.state === 2 ? '#ffb02e' : '#b9c4d6'; c.fillText(P.DRIFT_NAMES[s.state] + ' ' + (-v.fr.beta * D).toFixed(0) + '° (nishon ' + (s.target * D * s.dir).toFixed(0) + '°) ' + (s.state ? s.how : ''), 12, y); } c.fillStyle = '#7ee08a'; c.textAlign = 'right'; c.fillText(as, W - 12, y); c.textAlign = 'left'; y += 4;
      // g'ildiraklar: yuk ustuni + yo'l ustuni
      for (k = 0; k < 4; k++) {
        w = v.wheels[k]; var cm = d.cMax[w.axle], r = w.fz / d.fzStatic[w.axle]; y += 24;
        c.fillStyle = COL[k]; c.fillText(WN[k], 12, y); c.fillStyle = '#e8edf6'; c.fillText((w.fz / 1000).toFixed(1).padStart(5) + ' kN', 48, y);
        c.fillStyle = '#2a3344'; c.fillRect(112, y - 9, 84, 9); c.fillStyle = r > 3 ? '#ff5b5b' : COL[k]; c.fillRect(112, y - 9, Math.min(84, r * 28), 9); c.fillStyle = '#fff'; c.fillRect(140, y - 11, 1, 13);
        c.fillStyle = '#2a3344'; c.fillRect(202, y - 9, 70, 9); c.fillStyle = '#7a3542'; c.fillRect(202 + 70 * (1 - d.bumpStopZone), y - 9, 70 * d.bumpStopZone, 9); c.fillStyle = w.grounded ? '#9fe3b4' : '#69758a'; c.fillRect(202 + Math.min(67, 70 * w.c / cm), y - 11, 3, 13);
        c.fillStyle = '#8c98ac'; c.fillText(w.grounded ? 's' + w.s.toFixed(1).padStart(4) + ' ' + P.SURFACES[w.surf].name.slice(0, 6) : 'havoda', 278, y); c.font = '9.5px ui-monospace, Consolas, monospace'; c.fillText('κ' + w.kappa.toFixed(2).padStart(6) + '  α' + (w.alpha * D).toFixed(1).padStart(6) + '°  ω' + w.om.toFixed(0).padStart(4), 112, y + 9); c.font = '11.5px ui-monospace, Consolas, monospace';
      }
      y += 21; c.fillStyle = '#8c98ac'; c.font = '10px system-ui'; c.fillText('yuk (chiziq = statik)', 104, y); c.fillText("yo'l (qizil = tirak)", 208, y); y += 8;
      var gh = H - y - 10, gx = 12, gw = W - 24; c.fillStyle = '#0a0e15'; c.fillRect(gx, y, gw, gh);
      c.strokeStyle = '#2a3344'; c.beginPath(); c.moveTo(gx, y + gh - gh / 5); c.lineTo(gx + gw, y + gh - gh / 5); c.stroke();
      for (k = 0; k < 5; k++) {
        c.strokeStyle = k < 4 ? COL[k] : '#ffffff'; c.lineWidth = k < 4 ? 1 : 1.6; c.beginPath();
        for (i = 0; i < N; i++) { var val = buf[k][(bi + i) % N], py = k < 4 ? gh - val * gh / 5 : gh * 0.8 - val * gh * 0.8; py = py < 1 ? 1 : py > gh - 1 ? gh - 1 : py; if (i) c.lineTo(gx + gw * i / N, y + py); else c.moveTo(gx, y + py); }
        c.stroke();
      }
      c.lineWidth = 1; c.fillStyle = '#8c98ac'; c.fillText('rangli: g\'ildirak yuki · oq: kuzov balandligi', gx + 5, y + 12);
    };
  };

  // nurlar (kulrang) va yer kuchi vektorlari (rangli) — bitta LineSegments, xotira ajratilmaydi
  P.DebugLines = function (scene) {
    var nr = P.CONST.rayOffsets.length, n = 4 * nr + 4 * 3 + 3 + 4 * 2, pos = new Float32Array(n * 6), col = new Float32Array(n * 6), g = new THREE.BufferGeometry(), t = new THREE.Color(), o = new Float64Array(3);
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    var m = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ vertexColors: true, depthTest: false, transparent: true })); m.frustumCulled = false; m.renderOrder = 9; scene.add(m);
    var i = 0;
    function seg(x, y, z, a, b, c2, hex) { t.set(hex); pos[i] = x; pos[i + 1] = y; pos[i + 2] = z; pos[i + 3] = a; pos[i + 4] = b; pos[i + 5] = c2; for (var k = 0; k < 6; k += 3) { col[i + k] = t.r; col[i + k + 1] = t.g; col[i + k + 2] = t.b; } i += 6; }
    this.mesh = m;
    this.update = function (v) {
      var B = v.body, R = B.R, d = v.d, r = d.wheelR; i = 0;
      for (var k = 0; k < 4; k++) {
        var w = v.wheels[k], a = w.axle, hub = d.hubY0[a] + w.vis; B.toWorld(o, w.x, hub, w.z);
        for (var j = 0; j < nr; j++) { var s = P.CONST.rayOffsets[j] * r, L = Math.sqrt(r * r - s * s), x = o[0] + R[0] * s, y = o[1] + R[1] * s, z = o[2] + R[2] * s; seg(x, y, z, x - R[3] * L, y - R[4] * L, z - R[5] * L, w.grounded ? 0xffffff : 0x667788); }
        var f = w.fz / d.fzStatic[a] * 0.55, qx = w.px + w.nx * f, qy = w.py + w.ny * f, qz = w.pz + w.nz * f, h = Math.min(0.12, f * 0.3), c = f > 1.6 ? 0xff4040 : 0x40ff80;
        if (!w.grounded) { qx = w.px = o[0]; qy = w.py = o[1]; qz = w.pz = o[2]; h = 0; }
        seg(w.px, w.py, w.pz, qx, qy, qz, c); seg(qx, qy, qz, qx - w.nx * h + R[0] * h * 0.5, qy - w.ny * h, qz - w.nz * h + R[2] * h * 0.5, c); seg(qx, qy, qz, qx - w.nx * h - R[0] * h * 0.5, qy - w.ny * h, qz - w.nz * h - R[2] * h * 0.5, c);
      }
      // shina kuchlari: bo'ylama (sariq) va yon (moviy)
      for (k = 0; k < 4; k++) { w = v.wheels[k]; var kf = w.grounded ? 0.55 / d.fzStatic[w.axle] : 0, X = w.px, Y = w.py + 0.03, Z = w.pz; seg(X, Y, Z, X + w.fwx * w.fx * kf, Y + w.fwy * w.fx * kf, Z + w.fwz * w.fx * kf, 0xffd23f); seg(X, Y, Z, X + w.rx * w.fy * kf, Y + w.ry * w.fy * kf, Z + w.rz * w.fy * kf, 0x4db4ff); }
      var p = B.p, q = 0.25; for (k = 0; k < 9; k += 3) seg(p[0] - R[k] * q, p[1] - R[k + 1] * q, p[2] - R[k + 2] * q, p[0] + R[k] * q, p[1] + R[k + 1] * q, p[2] + R[k + 2] * q, 0xff40ff);
      g.attributes.position.needsUpdate = true; g.attributes.color.needsUpdate = true;
    };
  };
})(typeof window !== 'undefined' ? window : globalThis);
