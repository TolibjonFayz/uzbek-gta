// ============ Tire — birlashgan sirpanish modeli (kappa + alpha), g'ildirak aylanishi, turish ishqalanishi ============
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, c = new Float64Array(3);
  // mu(s)/s: s = 1 da cho'qqi, keyin slideAt gacha silliq tushadi
  function muOverS(s, mu, slide, at) {
    if (s < 1) return mu * (1.5 - 0.5 * s * s);
    var x = (s - 1) / (at - 1); if (x > 1) x = 1;
    return mu * (1 - (1 - slide) * x * x * (3 - 2 * x)) / s;
  }
  P.muOverS = muOverS;

  P.stepTires = function (v, dt) {
    var B = v.body, R = B.R, d = v.d, r = d.wheelR, N = d.wheelSub, h = dt / N, ks = 2 * Math.PI * d.staticHz, worst = 0;
    for (var i = 0; i < 4; i++) {
      var w = v.wheels[i], a = w.axle, I = d.wheelInertia + w.Ie, om = w.om, k, x;
      if (!w.grounded || w.fz <= 0) {                                   // havoda: faqat moment va tormoz
        om += w.Td * dt / I; x = (w.Tb + 2) * dt / I; om = om > x ? om - x : om < -x ? om + x : 0;
        w.om = om; w.kappa = w.s = w.fx = w.fy = 0; w.alpha *= 0.9; w.bx = w.by = 0; w.ang += om * dt; continue;
      }
      // kontakt tekisligidagi g'ildirak o'qlari
      var cs = Math.cos(w.steer), sn = Math.sin(w.steer), fx = R[0] * cs + R[6] * sn, fy = R[1] * cs + R[7] * sn, fz = R[2] * cs + R[8] * sn, nx = w.nx, ny = w.ny, nz = w.nz, q = fx * nx + fy * ny + fz * nz;
      fx -= nx * q; fy -= ny * q; fz -= nz * q; q = 1 / Math.sqrt(fx * fx + fy * fy + fz * fz); fx *= q; fy *= q; fz *= q;
      var rx = fy * nz - fz * ny, ry = fz * nx - fx * nz, rz = fx * ny - fy * nx;
      B.velAt(c, w.px, w.py, w.pz);
      var vx = c[0] * fx + c[1] * fy + c[2] * fz, vy = c[0] * rx + c[1] * ry + c[2] * rz, av = vx < 0 ? -vx : vx, sp = Math.sqrt(vx * vx + vy * vy);
      w.vx = vx; w.vy = vy; w.fwx = fx; w.fwy = fy; w.fwz = fz; w.rx = rx; w.ry = ry; w.rz = rz;
      var surf = P.SURFACES[w.surf], ls = 1 - d.loadSens * (w.fz / d.fzStatic[a] - 1); ls = ls < 0.65 ? 0.65 : ls > 1.06 ? 1.06 : ls;
      var mu = d.muMax * (a ? d.gripRear : d.gripFront) * surf.grip * ls * (a ? 1 + d.nitroGrip * v.in.nitro : 1), latK = v.gripMul[a]; w.mu = mu;
      // yon sirpanish burchagi, relaksatsiya uzunligi bilan
      var at = Math.atan2(vy, av > d.vMin ? av : d.vMin); w.alpha += (at - w.alpha) * (1 - Math.exp(-dt * (sp > 2 ? sp : 2) / d.relaxLen));
      var sy = w.alpha / d.aPk[a], kp = d.kappaPeak, F = w.fz, Fx = 0, Fy = 0, sx = 0, s = 0, Tb = w.Tb + surf.roll * F * r;
      for (k = 0; k < N; k++) {
        // yarim-oshkormas integratsiya: bo'ylama shina juda qattiq prujina, oddiy usul tebranib ketadi
        var ar = om * r, ab = ar < 0 ? -ar : ar, den = av > ab ? av : ab; if (den < d.vMin) den = d.vMin;
        sx = (ar - vx) / den / kp; s = Math.sqrt(sx * sx + sy * sy); var f0 = muOverS(s, mu, d.muSlide, d.slideAt) * F * sx * (sx < 0 && w.Tb > 5 ? d.brakeGrip : 1);
        var a2 = ar + 0.2, b2 = a2 < 0 ? -a2 : a2, d2 = av > b2 ? av : b2; if (d2 < d.vMin) d2 = d.vMin;
        var s2 = (a2 - vx) / d2 / kp, f2 = muOverS(Math.sqrt(s2 * s2 + sy * sy), mu, d.muSlide, d.slideAt) * F * s2 * (s2 < 0 && w.Tb > 5 ? d.brakeGrip : 1), dF = (f2 - f0) / 0.2 * r; if (dF < 0) dF = 0;
        var Ie = I + h * r * dF; om += h * (w.Td - r * f0) / Ie; x = Tb * h / Ie; om = om > x ? om - x : om < -x ? om + x : 0;
        ar = om * r; ab = ar < 0 ? -ar : ar; den = av > ab ? av : ab; if (den < d.vMin) den = d.vMin;
        sx = (ar - vx) / den / kp; s = Math.sqrt(sx * sx + sy * sy); q = muOverS(s, mu, d.muSlide, d.slideAt) * F; Fx += q * sx * (sx < 0 && w.Tb > 5 ? d.brakeGrip : 1); Fy -= q * sy;
      }
      Fx /= N; Fy *= latK / N;
      // past tezlik: haqiqiy turish ishqalanishi (prujina-dempfer), mu*Fz bilan cheklangan
      var wS = 1 - P.smooth(d.staticV[0], d.staticV[1], sp);
      if (wS > 0) {
        var mc = d.corner[a], K = mc * ks * ks, C = 2 * d.staticDamp * mc * ks, lim = mu * F, lk = om === 0 && w.Tb > 5;
        w.by += vy * dt; w.bx = lk ? w.bx + vx * dt : 0;
        var gy = -(K * w.by + C * vy), gx = lk ? -(K * w.bx + C * vx) : Fx, bl = w.Tb / r; if (lk && Math.abs(gx) > bl) { gx = gx < 0 ? -bl : bl; }
        var m = Math.sqrt(gx * gx + gy * gy); if (m > lim) { q = lim / m; gx *= q; gy *= q; w.by *= 0.9; w.bx *= 0.9; }
        Fx += (gx - Fx) * wS; Fy += (gy - Fy) * wS;
      } else { w.bx = w.by = 0; }
      w.om = om; w.ang += om * dt; w.kappa = sx * kp; w.s = s; w.fx = Fx; w.fy = Fy; if (s > worst && sp > 2) worst = s;
      // kuch kontakt nuqtasiga (sozlanadigan balandlikda) qo'yiladi: qiyshayish va sho'ng'ish shundan chiqadi
      var hg = B.p[1] - w.py, hy = hg * d.forceHeight[0], hx = hg * d.forceHeight[1];
      B.addForceAt(fx * Fx, fy * Fx, fz * Fx, w.px + nx * hx, w.py + ny * hx, w.pz + nz * hx);
      B.addForceAt(rx * Fy, ry * Fy, rz * Fy, w.px + nx * hy, w.py + ny * hy, w.pz + nz * hy);
    }
    v.slip = worst;
  };
})(typeof window !== 'undefined' ? window : globalThis);
