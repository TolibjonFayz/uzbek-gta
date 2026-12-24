// ============ Drivetrain — dvigatel, uzatmalar, differensial, tormozlar, ABS/TC ============
// RPM yetaklovchi g'ildiraklardan keladi; past tezlikda gidrotransformator sirpanib joyidan qo'zg'atadi.
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, R2 = 30 / Math.PI;
  P.gearRatio = function (d, g) { return g === 0 ? -d.reverseGear * d.final : d.gears[g - 1] * d.final; };
  P.stepDrivetrain = function (v, dt) {
    var d = v.d, D = v.dt, n = v.in, W = v.wheels, f = v.fr, i, w, fs = d.frontShare, r = d.wheelR, red = d.rpm[2], idle = d.rpm[0];
    var om = (W[0].om + W[1].om) * 0.5 * fs + (W[2].om + W[3].om) * 0.5 * (1 - fs), ratio = P.gearRatio(d, D.gear), wr = om * ratio * R2; if (wr < 0) wr = 0;
    D.sinceShift += dt;
    // --- avtomat ---
    var thr = n.throttle, road = f.vx / r * R2, drifting = v.drift && v.drift.k > 0.3, spin = 0;
    for (i = fs > 0.5 ? 0 : 2; i < (fs > 0.5 ? 2 : 4); i++) if (W[i].grounded && W[i].kappa > spin) spin = W[i].kappa;
    if (D.shiftT > 0) { D.shiftT -= dt; if (D.shiftT <= 0) { D.gear = D.nextGear; D.sinceShift = 0; ratio = P.gearRatio(d, D.gear); } }
    else if (D.gear > 0) {
      var g = D.gear, want = 0, rr = road * Math.abs(ratio);
      if (D.manual) { if (v.raw.shift) { want = v.raw.shift; v.raw.shift = 0; } }
      else if (D.sinceShift > d.shiftHold && v.groundedCount > 1) {
        var up = (d.shiftUp[0] + (d.shiftUp[1] - d.shiftUp[0]) * thr) * red, down = (d.shiftDown[0] + (d.shiftDown[1] - d.shiftDown[0]) * Math.max(thr, n.brake)) * red;
        var ru = spin < d.kappaPeak * 1.6 && wr > rr ? wr : rr;   // oddiy tortish sirpanishida — g'ildirak aylanishi, kuchli buksda — yo'l tezligi
        if (g < d.gears.length && ru > up && !drifting && spin < d.kappaPeak * 4) want = 1;
        else if (g > 1 && rr < down && rr * d.gears[g - 2] / d.gears[g - 1] < up * 0.86) want = -1;
      }
      if (want && g + want >= 1 && g + want <= d.gears.length && (want > 0 || rr * d.gears[g - 2] / d.gears[g - 1] < red)) { D.nextGear = g + want; D.shiftT = d.shiftTime; }
    }
    // --- dvigatel ---
    var stall = idle + (d.stallRpm - idle) * thr, low = D.gear <= 1, tgt = low && wr < stall ? stall : wr < idle ? idle : wr;
    if (D.shiftT > 0) tgt = Math.max(idle, wr * d.gears[Math.max(0, D.nextGear - 1)] / d.gears[Math.max(0, D.gear - 1)]);
    if (!v.groundedCount && thr > 0.1) tgt = Math.max(tgt, idle + (red - idle) * thr * 0.9);
    D.rpm += (Math.min(tgt, red * 1.03) - D.rpm) * (1 - Math.exp(-dt / 0.035));
    if (wr > red) D.cut = 0.05; else if (D.cut > 0) D.cut -= dt;
    var lim = D.cut > 0 ? 0 : P.smooth(1.0, 0.985, wr / red), shiftK = D.shiftT > 0 ? 0.12 : P.smooth(0, 0.06, D.sinceShift) * 0.88 + 0.12;
    var rv = D.gear === 0 ? P.smooth(1, 0.8, wr / (red * d.reverseMax)) : 1;
    var T = d.torqueAt(D.rpm) * thr * (1 - d.damagePower * v.damage.engine) * lim * rv * (1 + d.nitroTorque * n.nitro), conv = low && wr < stall ? 1 + (d.converter - 1) * (1 - wr / stall) : 1;
    var clutch = P.smooth(idle * 0.5, idle * 1.3, wr);
    D.torque = T; T = T * conv - d.tq * d.engineBrake * (1 - thr) * (D.rpm / red) * clutch;
    T *= shiftK * (1 - n.handbrake);
    var Tw = T * ratio * d.efficiency, locked = low && wr < stall ? 0 : 1, Ie = d.engineInertia * ratio * ratio * locked * (D.shiftT > 0 ? 0 : 1) * (1 - n.handbrake);
    // --- taqsimlash: o'qlar, differensial (qulflash cheklangan) ---
    var bt = d.brakeG * d.mass * P.CONST.gravity * r * n.brake; D.tcOn = 0; D.absOn = 0;
    for (var a = 0; a < 2; a++) {
      var share = a ? 1 - fs : fs, L = W[a * 2], Q = W[a * 2 + 1], ta = Tw * share, ie = Ie * share * share * 0.5, I = d.wheelInertia + ie;
      var lk = 0; if (share > 0 && d.lsd[a] > 0) { var mx = 60 + d.lsd[a] * Math.abs(ta) * 0.5; lk = (L.om - Q.om) * 0.25 * I / dt; lk = lk > mx ? mx : lk < -mx ? -mx : lk; }
      L.Td = ta * 0.5 - lk; Q.Td = ta * 0.5 + lk; L.Ie = Q.Ie = ie;
      var hb = a ? d.handbrakeG * d.mass * P.CONST.gravity * r * 0.5 * n.handbrake : 0;
      for (i = 0; i < 2; i++) {
        w = W[a * 2 + i]; var cap = w.mu * w.fz * r, sy = w.alpha / d.aPk[a], room = Math.sqrt(Math.max(0.12, 1 - Math.min(1, sy * sy) * 0.9)), b = bt * (a ? 1 - d.brakeBias : d.brakeBias) * 0.5;
        if (a && w.grounded && w.mu > 0 && b > cap * d.brakeGrip * d.rearValve) b = cap * d.brakeGrip * d.rearValve;   // orqa tormoz klapani: orqa g'ildirak olddan oldin qulflanmaydi
        // ABS/TC: shina ko'tara oladigan momentdan oshirmaydi (kuch darajasi 0..1)
        if (d.abs > 0 && w.grounded && Math.abs(w.vx) > 2 && cap > 0) { var ba = cap * d.brakeGrip * 0.97 * room; if (b > ba) { b += (ba - b) * d.abs; D.absOn = 1; } }
        if (d.tc > 0 && w.grounded && share > 0 && !drifting) { var ma = cap * room * (1 - 0.55 * P.smooth(0.9, 1.7, w.kappa / d.kappaPeak)) + ie * 26; if (w.Td > ma && ratio > 0) { w.Td += (ma - w.Td) * Math.min(1, d.tc * 1.4); D.tcOn = 1; } }
        if (drifting && d.driftAssist > 0 && share > 0 && w.grounded) { var da = cap * (d.driftDrive[0] + d.driftDrive[1] * thr * thr) + ie * 10; if (w.Td > da) w.Td += (da - w.Td) * v.drift.k * d.driftAssist; }
        w.Tb = b + hb;
      }
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
