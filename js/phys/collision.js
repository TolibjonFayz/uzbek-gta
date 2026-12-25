// ============ CollisionResponse + Damage — devor/ustun, boshqa mashina, tezkor uchish (CCD), shikast ta'siri ============
// Mashina yonboshdan 4 doira zanjiri: devor, ustun va burchaklarga bir xil ishlaydi (ustun ikki nuqta orasidan o'tib ketmaydi).
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, o = new Float64Array(3), c = new Float64Array(3);
  P.initCollision = function (v) { v.hit = { n: 0, vn: 0, vt: 0, x: 0, y: 0, z: 0, nx: 0, nz: 0, seq: 0, J: 0, glance: false }; v.damage = { engine: 0, steer: 0, on: true }; };

  // impuls: kontakt nuqtasi og'irlik markazi balandligida (devor mashinani ag'darmaydi), burilish yelkasi sozlanadi
  P.contactImpulse = function (v, px, pz, nx, nz, vn, vt, tx, tz, rest, fr, arm) {
    var B = v.body, rx = (px - B.p[0]) * arm, rz = (pz - B.p[2]) * arm, im = B.invMassAlong(nx, 0, nz, rx, 0, rz), j = -(1 + rest) * vn / im;
    B.applyImpulse(nx * j, 0, nz * j, rx, 0, rz);
    var jt = Math.min(fr * j, vt / B.invMassAlong(tx, 0, tz, rx, 0, rz) * 0.5); B.applyImpulse(-tx * jt, 0, -tz * jt, rx, 0, rz);
    return j;
  };

  P.solveWalls = function (v, dt) {
    var W = v.world, B = v.body, d = v.d, r = d.wid / 2, xm = d.axleX[0] + d.overhang - d.len / 2, span = d.len / 2 - r, H = v.hit, bot = B.p[1] - d.comHeight + 0.25;
    for (var i = 0; i < 4; i++) {
      B.toWorld(o, xm + span * (i / 1.5 - 1), 0, 0); var l = W.cell(o[0], o[2]);
      for (var k = 0; k < l.length; k++) {
        var b = W.boxes[l[k]]; if (!b.wall || b.off || bot > b.y + b.hy || bot + d.height - 0.35 < b.y - b.hy) continue;
        var R = b.R, dx = o[0] - b.x, dz = o[2] - b.z, a = R[0] * dx + R[2] * dz, e = R[6] * dx + R[8] * dz, qa = a < -b.hx ? -b.hx : a > b.hx ? b.hx : a, qe = e < -b.hz ? -b.hz : e > b.hz ? b.hz : e;
        var ua = a - qa, ue = e - qe, d2 = ua * ua + ue * ue, dep; if (d2 >= r * r) continue;
        if (d2 > 1e-8) { var L = Math.sqrt(d2); ua /= L; ue /= L; dep = r - L; }
        else { var pa = b.hx - Math.abs(a), pe = b.hz - Math.abs(e); if (pa < pe) { ua = a < 0 ? -1 : 1; ue = 0; dep = pa + r; } else { ua = 0; ue = e < 0 ? -1 : 1; dep = pe + r; } }
        var nx = R[0] * ua + R[6] * ue, nz = R[2] * ua + R[8] * ue, px = o[0] - nx * r, pz = o[2] - nz * r;
        B.velAt(c, px, B.p[1], pz); var vn = c[0] * nx + c[2] * nz, tx = c[0] - vn * nx, tz = c[2] - vn * nz, vt = Math.sqrt(tx * tx + tz * tz); if (vt > 1e-4) { tx /= vt; tz /= vt; }
        if (vn < 0) {
          var gl = -vn < vt * d.glanceTan, j = P.contactImpulse(v, px, pz, nx, nz, vn, vt, tx, tz, gl ? 0 : d.wallRestitution, gl ? d.wallFriction : d.wallFrictionHard, gl ? d.wallYaw : 0.75);
          // ishqalanib o'tganda kuzov devor bo'ylab tekislanadi: burish cheklangan impuls bilan so'nadi
          if (gl) { var wy = B.w[1] * 0.25, R0 = B.R; B.w[1] -= wy; }
          if (-vn > 1) { H.seq++; if (-vn > H.vn || !H.n) { H.vn = -vn; H.vt = vt; H.x = px; H.y = B.p[1]; H.z = pz; H.nx = nx; H.nz = nz; H.J = j; H.glance = gl; H.wall = b; } H.n++; }
        }
        var push = (dep - 0.005) * 0.5; if (push > 0) { if (push > 0.35) push = 0.35; B.p[0] += nx * push; B.p[2] += nz * push; o[0] += nx * push; o[2] += nz * push; }
      }
    }
  };

  // tez harakat: qadam 0.2 m bo'laklarga bo'linadi — 350 km/soatda ham yupqa devordan o'tib ketmaydi
  P.advance = function (v, dt) {
    var V = v.body.v, s = Math.sqrt(V[0] * V[0] + V[1] * V[1] + V[2] * V[2]) * dt, n = Math.ceil(s / P.CONST.ccdStep), i; if (n < 1) n = 1; if (n > 16) n = 16;
    for (i = 0; i < n; i++) { v.solveHull(dt / n, i); P.solveWalls(v, dt / n); v.body.integratePos(dt / n); }
  };

  // boshqa jism bilan impuls (mashina-mashina): J — N·s, nuqta dunyoda. PIT manyovri yelkadan o'zi chiqadi
  P.externalImpulse = function (v, jx, jz, px, pz, arm) { var B = v.body; B.applyImpulse(jx, 0, jz, (px - B.p[0]) * arm, 0, (pz - B.p[2]) * arm); };

  // shikast -> boshqaruv: rul tortishi va quvvat kamayishi (o'chirib qo'yish mumkin)
  P.addDamage = function (v, sev, side) { var D = v.damage; D.engine = Math.min(1, D.engine + sev * 0.5); D.steer = Math.max(-1, Math.min(1, D.steer + side * sev * 0.6)); };
  P.repair = function (v) { v.damage.engine = v.damage.steer = 0; };
})(typeof window !== 'undefined' ? window : globalThis);
