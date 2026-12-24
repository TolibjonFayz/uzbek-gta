// ============ Steering — tezlikka va shina sirpanishiga qarab rul burchagi + qarshi rul yordami ============
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, D = Math.PI / 180;
  P.curve = function (c, x) { if (x <= c[0][0]) return c[0][1]; for (var i = 1; i < c.length; i++) if (x <= c[i][0]) { var a = c[i - 1], b = c[i]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); } return c[c.length - 1][1]; };
  P.stepSteering = function (v, dt) {
    var d = v.d, f = v.fr, n = v.in.steer, s = v.st, sg = n < 0 ? -1 : 1, a = Math.abs(n), lock = d.steerLock * D;
    var dr = v.drift ? v.drift.k : 0, max = P.curve(d.steerCurve, Math.abs(f.vx) * 3.6) * D;
    // to'liq bosilganda old shina cho'qqi sirpanish atrofida ishlasin: ortiqcha burilsa ilashish yo'qoladi
    var lim = f.betaF * sg + d.aPk[0] * d.slipAim, m = P.smooth(4, 12, f.vx); if (lim < 0.02) lim = 0.02;
    var full = lim < max ? max + (lim - max) * m : max;
    // qarshi rul: kuzov sirpansa, g'ildiraklar harakat yo'nalishiga buriladi; o'yinchi ustiga qo'shadi
    var over = Math.abs(f.beta) - d.counterFrom * D, cs = over > 0 ? f.betaF * P.smooth(0, 8 * D, over) * d.counterSteer : 0;
    if (dr > 0 && d.driftAssist > 0) { var cd = f.betaF * (0.80 + 0.18 * d.gripDriftBalance); cs += (cd - cs) * dr * d.driftAssist; full += (d.aPk[0] * 0.85 + 6 * D * d.gripDriftBalance - full) * dr; }
    else if (over > 0 && full < 0.1) full = 0.1;
    var t = cs + sg * a * full + d.damagePull * D * v.damage.steer * m; t = t > lock ? lock : t < -lock ? -lock : t;
    var rate = (d.steerIn * 0.9 + 2.5) * dt; s.angle += t - s.angle > rate ? rate : t - s.angle < -rate ? -rate : t - s.angle;
    // Akkerman: ichki g'ildirak ko'proq buriladi
    var q = s.angle, L = d.wheelbase, tr = d.track[0] / 2 * d.ackermann, tn = Math.tan(q);
    v.wheels[0].steer = Math.atan(L * tn / (L + tr * tn)); v.wheels[1].steer = Math.atan(L * tn / (L - tr * tn));   // 0 — chap, 1 — o'ng
  };
})(typeof window !== 'undefined' ? window : globalThis);
