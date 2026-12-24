// ============ StabilityAssist + AirControl — barqarorlik (ESC), havoda yengil nazorat, ag'darilganda turg'izish ============
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, D = Math.PI / 180;
  function torqueLocal(B, x, y, z) { var R = B.R, T = B.T; T[0] += R[0] * x + R[3] * y + R[6] * z; T[1] += R[1] * x + R[4] * y + R[7] * z; T[2] += R[2] * x + R[5] * y + R[8] * z; }
  P.stepAssists = function (v, dt) {
    var d = v.d, f = v.fr, B = v.body, n = v.in, W = v.wheels, dr = v.drift ? v.drift.k : 0; v.escOn = 0;
    // --- ESC: drift niyati bo'lsa o'chadi ---
    var intent = Math.max(dr, n.handbrake);
    if (d.esc > 0 && v.groundedCount >= 3 && f.vx > 6 && intent < 0.9) {
      var gl = d.muMax * 9.81 * 0.95 / f.vx, k = v.st.angle, want = f.vx * k / (d.wheelbase + 0.0028 * f.vx * f.vx * d.wheelbase); want = want > gl ? gl : want < -gl ? -gl : want;
      var over = Math.abs(f.beta) - 6 * D, e = 0, cap = B.I[1] * 4.5 * d.esc * (1 - intent);
      if (over > 0) e = (want + f.course) * 0.5 + (f.beta > 0 ? 1 : -1) * over * 5 - f.yaw; else if ((f.yaw - want) * (want < 0 ? -1 : 1) > 0.12 && Math.abs(f.yaw) > gl) e = want - f.yaw;
      if (e) { var t = B.I[1] * 7 * e; t = t > cap ? cap : t < -cap ? -cap : t; torqueLocal(B, 0, -t, 0); v.escOn = Math.abs(t) / (cap + 1); }
    }
    // --- havo: harakat miqdoriga tegilmaydi, faqat yumshoq burchak nazorati va yerga tekislash ---
    if (v.groundedCount === 0) {
      v.airT = (v.airT || 0) + dt;
      if (v.airT > 0.15 && f.up > 0.2) {
        var R = B.R, w = B.w, wx = w[0] * R[0] + w[1] * R[1] + w[2] * R[2], wz = w[0] * R[6] + w[1] * R[7] + w[2] * R[8], I = B.I, a = d.airControl, pitch = (v.raw.brake - v.raw.throttle) * 0.10;
        torqueLocal(B, I[0] * a * (R[7] * 5 - wx * 2.2 + n.steer * 0.5), 0, I[2] * a * (-(R[1] - pitch) * 5 - wz * 2.2));
      }
    } else { if (v.airT > 0.25) v.landT = d.landSoft; v.airT = 0; }
    if (v.landT > 0) { v.landT -= dt; var q = 0.72 + 0.28 * (1 - v.landT / d.landSoft); v.gripMul[0] = q; if (v.gripMul[1] > q) v.gripMul[1] = q; } else v.gripMul[0] += (1 - v.gripMul[0]) * 0.2;
    // --- ag'darilgan: rul bilan chayqatib turg'izish ---
    if (f.up < 0.35 && f.speed < 6 && v.groundedCount < 3) { v.flipT = (v.flipT || 0) + dt; if (v.flipT > 0.6) { var s = v.raw.steer || (v.flipT > 2.5 ? (B.R[7] > 0 ? 1 : -1) : 0); torqueLocal(B, I0(B) * d.flipTorque * s, 0, 0); } } else v.flipT = 0;
  };
  function I0(B) { return B.m; }
})(typeof window !== 'undefined' ? window : globalThis);
