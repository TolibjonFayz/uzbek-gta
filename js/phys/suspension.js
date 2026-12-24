// ============ Podveska: 4 mustaqil g'ildirak ============
// Har g'ildirak: 5 nur (g'ildirak aylanasi bo'ylab) -> siqilish -> prujina + amortizator + tirak + stabilizator.
// Kuch kontakt nuqtasiga, yer normali bo'ylab qo'yiladi: qiyshayish, sho'ng'ish va cho'kish kuchlardan O'ZI chiqadi.
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {};
  var hit = { hit: false, t: 0, nx: 0, ny: 1, nz: 0, surf: 0, box: -1 }, o = new Float64Array(3);

  P.makeWheels = function (d) {
    var out = [];
    for (var i = 0; i < 4; i++) {
      var ax = i >> 1, side = i & 1 ? 1 : -1;                 // 0 old-chap, 1 old-o'ng, 2 orqa-chap, 3 orqa-o'ng
      out.push({
        i: i, axle: ax, side: side, x: d.axleX[ax], z: side * d.track[ax] / 2 + d.comZ,
        c: 0, cRaw: 0, cv: 0, grounded: false, fz: 0, fSpring: 0, fDamp: 0, fStop: 0, fArb: 0,
        nx: 0, ny: 1, nz: 0, px: 0, py: 0, pz: 0, surf: 0, vis: 0
      });
    }
    return out;
  };

  P.stepSuspension = function (veh, dt) {
    var B = veh.body, R = B.R, d = veh.d, W = veh.world, K = P.CONST, ws = veh.wheels, off = K.rayOffsets, r = d.wheelR, i, w;
    var ux = R[3], uy = R[4], uz = R[5], fx = R[0], fy = R[1], fz = R[2];
    var lag = 1 - Math.exp(-dt / d.tireLag);
    veh.groundedCount = 0;

    for (i = 0; i < 4; i++) {
      w = ws[i];
      var a = w.axle, cMax = d.cMax[a], top = d.hubY0[a] + cMax + r, best = 1e9, len = top - d.hubY0[a] + r;
      w.grounded = false;
      B.toWorld(o, w.x, top, w.z);
      for (var k = 0; k < off.length; k++) {
        var s = off[k] * r, arc = Math.sqrt(r * r - s * s);
        if (!W.raycast(o[0] + fx * s, o[1] + fy * s, o[2] + fz * s, -ux, -uy, -uz, len, hit)) continue;
        if (hit.nx * ux + hit.ny * uy + hit.nz * uz < K.minGroundCos) continue;
        var hub = hit.t - arc;                               // shu nurga ko'ra gupchakning "tom"dan masofasi
        if (hub < best) {
          best = hub; w.nx = hit.nx; w.ny = hit.ny; w.nz = hit.nz; w.surf = hit.surf;
          w.px = o[0] + fx * s - ux * hit.t; w.py = o[1] + fy * s - uy * hit.t; w.pz = o[2] + fz * s - uz * hit.t;
        }
      }
      var cRaw = best < 1e8 ? top - best - d.hubY0[a] : -1, prev = w.c;
      if (cRaw > 0 && P.SURFACES[w.surf].rough > 0) cRaw += P.SURFACES[w.surf].rough * d.roughHeight * (Math.sin(w.px * 2.9 + w.pz * 0.7) + Math.sin(w.pz * 3.7 - w.px * 1.3));   // notekis yuza
      if (cRaw > 0) {
        w.grounded = true; veh.groundedCount++;
        w.c += (cRaw - w.c) * lag;                             // cheklanmaydi: aks holda tirakda so'ndirish yo'qolib, mashina otilib ketadi
        if (w.c < prev - d.droopSpeed * dt) w.c = prev - d.droopSpeed * dt;
      } else {
        w.c = prev > d.droopSpeed * dt ? prev - d.droopSpeed * dt : 0;
      }
      w.cRaw = cRaw; w.cv = (w.c - prev) / dt;
      w.vis = w.c < cMax ? w.c : cMax;
    }

    for (i = 0; i < 4; i++) {
      w = ws[i]; a = w.axle;
      if (!w.grounded) { w.fz = w.fSpring = w.fDamp = w.fStop = w.fArb = 0; continue; }
      var other = ws[i ^ 1], v = w.cv, c = v > 0 ? d.cBump[a] : d.cReb[a], av = v < 0 ? -v : v, zone = d.cMax[a] * d.bumpStopZone, over = (w.c - (d.cMax[a] - zone)) / zone;
      var eff = av <= d.damperKnee ? av : d.damperKnee + (av - d.damperKnee) * (v < 0 ? d.damperHighReb : d.damperHigh);
      w.fSpring = d.kSpring[a] * w.c;
      w.fDamp = v < 0 ? -c * eff : c * eff;
      if (over > 0) {
        var st = d.kSpring[a] * d.bumpStopRate * zone * over * over, sm = d.bumpStopMax * d.fzStatic[a];
        // siqilishda to'liq kuch, qaytishda ozgina: tezlik bo'yicha silliq o'tish (zarba bo'lmasin)
        var bl = v >= 0 ? 1 : 1 + v / d.damperKnee; if (bl < 0) bl = 0;
        w.fStop = (st < sm ? st : sm) * (d.bumpStopReturn + (1 - d.bumpStopReturn) * bl);
      } else w.fStop = 0;
      w.fArb = d.kArb[a] * (w.c - other.c);
      var f = w.fSpring + w.fDamp + w.fStop + w.fArb, cap = d.fzStatic[a] * d.maxLoadFactor;
      w.fz = f < 0 ? 0 : f > cap ? cap : f;                   // podveska mashinani yerga tortmaydi
      B.addForceAt(w.nx * w.fz, w.ny * w.fz, w.nz * w.fz, w.px, w.py, w.pz);
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
