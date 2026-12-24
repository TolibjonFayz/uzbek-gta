// ============ DriftAssist — GRIP -> ENTRY -> DRIFT -> EXIT ============
// Drift avval shina modelidan chiqadi; bu qatlam faqat: orqa yon ilashishni silliq pasaytiradi va
// CHEKLANGAN burish momenti bilan o'yinchi so'ragan burchakni ushlashga yordam beradi. Tezlik/burilish to'g'ridan-to'g'ri qo'yilmaydi.
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, D = Math.PI / 180, GRIP = 0, ENTRY = 1, DRIFT = 2, EXIT = 3;
  P.DRIFT_NAMES = ['GRIP', 'ENTRY', 'DRIFT', 'EXIT'];
  P.resetDrift = function (v) { var s = v.drift; s.state = GRIP; s.t = 0; s.k = 0; s.dir = 1; s.angle = 0; s.target = 0; s.torque = 0; s.tap = s.lift = s.flick = s.ft = s.fh = s.fy = s.off = s.time = 0; s.how = ''; s.prevB = s.prevT = 0; s.sw = 0; s.fd = 0; };
  function enter(s, how, dir) { s.state = ENTRY; s.t = 0; s.how = how; s.dir = dir; s.time = 0; }

  P.stepDrift = function (v, dt) {
    var d = v.d, n = v.in, r = v.raw, f = v.fr, s = v.drift; if (!s) { s = v.drift = {}; P.resetDrift(v); }
    var A = d.driftAssist, bal = d.gripDriftBalance, st = n.steer, as = Math.abs(st), dir = st < 0 ? -1 : 1, kmh = f.vx * 3.6, ok = kmh > d.driftMinSpeed && v.groundedCount >= 2;
    s.t += dt; s.angle = -f.beta * s.dir;                                  // > 0 — burilish tomoniga sirpanish
    // --- kirish usullarini kuzatish ---
    if (r.brake > 0.4) { s.tap = s.prevB > 0.4 ? s.tap + dt : dt; } else if (s.tap > 0) { s.tap = s.tap > 0 && s.tap < d.driftTapMax ? -0.30 : 0; } else if (s.tap < 0) s.tap = Math.min(0, s.tap + dt);
    if (r.throttle < 0.2) s.lift = s.prevT > 0.6 || s.lift > 0 ? s.lift + dt : 0; else if (s.lift > 0) { s.lift = r.throttle > 0.7 && s.lift > 0.06 && s.lift < 0.7 ? -0.30 : (r.throttle > 0.7 ? 0 : s.lift); } else if (s.lift < 0) s.lift = Math.min(0, s.lift + dt);
    // flick: bir tomonga kamida 0,2 s burilib, keyin tez teskari tomonga
    if (as > 0.55) { if (dir === s.fd) s.fh += dt; else { if (s.fh > 0.2 && s.ft > 0 && s.fy * s.fd > 0.12 && kmh > 65) s.flick = 0.30; s.fd = dir; s.fh = 0; } s.ft = 0.45; s.fy = f.yaw; } else if (s.ft > 0) s.ft -= dt; else s.fh = 0;
    if (s.flick > 0) s.flick -= dt;
    s.prevB = r.brake; s.prevT = r.throttle;

    if (s.state === GRIP || s.state === EXIT) {
      var need = 0.75 - 0.35 * bal;                                        // kerakli rul: driftga moyil mashinada kamroq
      if (ok && A > 0) {
        if (n.handbrake > 0.5 && as > 0.3) enter(s, 'handbrake', dir);
        else if (d.driftAuto && s.tap < 0 && as > need) { enter(s, 'brake', dir); s.tap = 0; }
        else if (d.driftAuto && s.lift < 0 && as > need) { enter(s, 'throttle', dir); s.lift = 0; }
        else if (d.driftAuto && s.flick > 0 && as > need && r.throttle > 0.2) { enter(s, 'flick', dir); s.flick = 0; }
        else { var nd = f.beta < 0 ? 1 : -1; if (Math.abs(f.beta) > 13 * D && n.throttle > 0.4 && (st * nd > 0.2 || bal > 0.5) && n.brake < 0.1) { s.dir = nd; s.state = DRIFT; s.t = 0; s.how = 'power'; s.time = 0; } }
      }
      if (s.state === EXIT && s.t > d.driftExit) { s.state = GRIP; s.t = 0; }
    } else if (s.state === ENTRY) {
      if (s.angle > 13 * D) { s.state = DRIFT; s.t = 0; s.off = 0; } else if (s.t > 0.9 || !ok) { s.state = EXIT; s.t = 0; }
    } else {
      s.time += dt; if (as > 0.35 && dir !== s.dir) { s.sw += dt; } else s.sw = 0;
      if (s.sw > 0.12 && s.angle < 9 * D && n.throttle > 0.2) { s.dir = dir; s.sw = 0; s.state = ENTRY; s.t = 0; s.how = 'link'; }   // ulangan drift
      if (n.throttle < 0.12 && n.handbrake < 0.3) s.off += dt; else s.off = Math.max(0, s.off - 2 * dt);
      if (s.off > 0.7 || n.brake > 0.5 && s.t > 0.4 || (s.angle < 5 * D && s.t > 0.45 && s.sw === 0) || kmh < d.driftMinSpeed * 0.55 || v.groundedCount < 2) { s.state = EXIT; s.t = 0; s.off = 0; }
    }
    // --- aralashtirish: hech narsa keskin o'zgarmaydi ---
    var on = (s.state === ENTRY || s.state === DRIFT) ? 1 : 0; s.k = P.toward(s.k, on, dt / (on ? 0.12 : d.driftExit));
    var gd = d.driftGrip[0] + (d.driftGrip[1] - d.driftGrip[0]) * bal, g = 1 - (1 - gd) * s.k * A; if (s.state === ENTRY) g -= 0.12 * A * s.k;
    v.gripMul[1] += (g - v.gripMul[1]) * (1 - Math.exp(-dt / 0.06));
    // --- burchak nazorati: rul — burchak, gaz — burchak va chiziq ---
    s.torque = 0;
    if (s.k > 0.01 && A > 0 && f.vx > 2) {
      var into = st * s.dir, lo = d.driftAngle[0], mid = d.driftAngle[1], hi = d.driftAngle[2], T = into >= 0 ? mid + (hi - mid) * into : mid + (mid - lo + (s.sw > 0 ? 24 : 0)) * into;
      var th = n.throttle; T *= th < 0.35 ? 0.55 + 0.45 * th / 0.35 : 1 + 0.22 * (th - 0.35) / 0.65; if (n.handbrake > 0.5) T *= 1.1; if (s.state === EXIT) T = 0;
      s.target = T * D;
      // kerakli burilish tezligi = yo'nalish burilishi + burchak xatosi; moment cheklangan, 60° dan keyin yo'qoladi -> spin mumkin
      var want = (f.course > 6 ? 6 : f.course < -6 ? -6 : f.course) + s.dir * d.driftKp * (s.target - s.angle), I = v.body.I[1], tq = I * d.driftKr * (want - f.yaw), cap = I * d.driftCap * (s.state === EXIT ? 0.6 : 1);
      var fade = 1 - P.smooth(58 * D, 72 * D, Math.abs(f.beta)); cap *= fade * s.k * A * P.smooth(2, 9, f.vx) * (v.groundedCount / 4);
      tq = tq > cap ? cap : tq < -cap ? -cap : tq; s.torque = tq;
      var R = v.body.R, X = v.body.T; X[0] -= R[3] * tq; X[1] -= R[4] * tq; X[2] -= R[5] * tq;   // yaw > 0 (o'ngga) = -Y
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
