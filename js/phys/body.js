// ============ RigidBody — 6 erkinlik darajali qattiq jism ============
// Lokal o'qlar: +X oldinga, +Y tepaga, +Z o'ngga. Boshlanish nuqtasi = og'irlik markazi.
// Qadam ichida xotira ajratilmaydi (hamma oraliq qiymatlar oldindan yaratilgan massivlarda).
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {};

  function RigidBody(mass, I) {
    this.m = mass; this.im = 1 / mass;
    this.I = new Float64Array(I); this.iI = new Float64Array([1 / I[0], 1 / I[1], 1 / I[2]]);
    this.p = new Float64Array(3); this.q = new Float64Array([0, 0, 0, 1]);   // x, y, z, w
    this.v = new Float64Array(3); this.w = new Float64Array(3);             // dunyo o'qlarida
    this.F = new Float64Array(3); this.T = new Float64Array(3);
    this.R = new Float64Array(9);                                           // ustunlar: lokal o'qlar dunyoda
    this.updateR();
  }
  var B = RigidBody.prototype;

  B.updateR = function () {
    var q = this.q, x = q[0], y = q[1], z = q[2], w = q[3], R = this.R;
    R[0] = 1 - 2 * (y * y + z * z); R[1] = 2 * (x * y + z * w); R[2] = 2 * (x * z - y * w);
    R[3] = 2 * (x * y - z * w); R[4] = 1 - 2 * (x * x + z * z); R[5] = 2 * (y * z + x * w);
    R[6] = 2 * (x * z + y * w); R[7] = 2 * (y * z - x * w); R[8] = 1 - 2 * (x * x + y * y);
  };
  B.toWorld = function (o, x, y, z) {                                       // nuqta
    var R = this.R, p = this.p;
    o[0] = p[0] + R[0] * x + R[3] * y + R[6] * z; o[1] = p[1] + R[1] * x + R[4] * y + R[7] * z; o[2] = p[2] + R[2] * x + R[5] * y + R[8] * z;
  };
  B.velAt = function (o, x, y, z) {                                         // dunyo nuqtasining tezligi
    var p = this.p, v = this.v, w = this.w, rx = x - p[0], ry = y - p[1], rz = z - p[2];
    o[0] = v[0] + w[1] * rz - w[2] * ry; o[1] = v[1] + w[2] * rx - w[0] * rz; o[2] = v[2] + w[0] * ry - w[1] * rx;
  };
  B.addForce = function (x, y, z) { var F = this.F; F[0] += x; F[1] += y; F[2] += z; };
  B.addForceAt = function (fx, fy, fz, x, y, z) {
    var F = this.F, T = this.T, p = this.p, rx = x - p[0], ry = y - p[1], rz = z - p[2];
    F[0] += fx; F[1] += fy; F[2] += fz;
    T[0] += ry * fz - rz * fy; T[1] += rz * fx - rx * fz; T[2] += rx * fy - ry * fx;
  };
  // tezliklarni yangilash (yarim-oshkor Eyler); giroskopik ta'sir integratePos'da, impuls momentini saqlash orqali
  B.integrateVel = function (dt) {
    var F = this.F, T = this.T, v = this.v, w = this.w, R = this.R, iI = this.iI, k = this.im * dt;
    v[0] += F[0] * k; v[1] += F[1] * k; v[2] += F[2] * k;
    var wx = R[0] * w[0] + R[1] * w[1] + R[2] * w[2], wy = R[3] * w[0] + R[4] * w[1] + R[5] * w[2], wz = R[6] * w[0] + R[7] * w[1] + R[8] * w[2];
    var tx = R[0] * T[0] + R[1] * T[1] + R[2] * T[2], ty = R[3] * T[0] + R[4] * T[1] + R[5] * T[2], tz = R[6] * T[0] + R[7] * T[1] + R[8] * T[2];
    var nx = wx + tx * iI[0] * dt, ny = wy + ty * iI[1] * dt, nz = wz + tz * iI[2] * dt;
    w[0] = R[0] * nx + R[3] * ny + R[6] * nz; w[1] = R[1] * nx + R[4] * ny + R[7] * nz; w[2] = R[2] * nx + R[5] * ny + R[8] * nz;
    F[0] = F[1] = F[2] = T[0] = T[1] = T[2] = 0;
  };
  // L (dunyodagi impuls momenti) bo'yicha burchak tezlikni joriy holatdan qayta hisoblash
  B.wFromL = function (lx, ly, lz) {
    var R = this.R, iI = this.iI, w = this.w;
    var a = (R[0] * lx + R[1] * ly + R[2] * lz) * iI[0], b = (R[3] * lx + R[4] * ly + R[5] * lz) * iI[1], c = (R[6] * lx + R[7] * ly + R[8] * lz) * iI[2];
    w[0] = R[0] * a + R[3] * b + R[6] * c; w[1] = R[1] * a + R[4] * b + R[7] * c; w[2] = R[2] * a + R[5] * b + R[8] * c;
  };
  B.integratePos = function (dt) {
    var p = this.p, v = this.v, w = this.w, R = this.R, I = this.I;
    p[0] += v[0] * dt; p[1] += v[1] * dt; p[2] += v[2] * dt;
    var a = (R[0] * w[0] + R[1] * w[1] + R[2] * w[2]) * I[0], b = (R[3] * w[0] + R[4] * w[1] + R[5] * w[2]) * I[1], c = (R[6] * w[0] + R[7] * w[1] + R[8] * w[2]) * I[2];
    var lx = R[0] * a + R[3] * b + R[6] * c, ly = R[1] * a + R[4] * b + R[7] * c, lz = R[2] * a + R[5] * b + R[8] * c;
    // o'rta nuqta usuli: yarim qadamdagi burchak tezlik bilan to'liq burish — moment saqlanadi, energiya siljimaydi
    var q = this.q, q0 = q[0], q1 = q[1], q2 = q[2], q3 = q[3];
    this.rotate(dt * 0.5); this.wFromL(lx, ly, lz);
    q[0] = q0; q[1] = q1; q[2] = q2; q[3] = q3;
    this.rotate(dt); this.wFromL(lx, ly, lz);
  };
  B.rotate = function (dt) {
    var w = this.w, q = this.q, h = 0.5 * dt;
    var x = q[0], y = q[1], z = q[2], s = q[3], a = w[0] * h, b = w[1] * h, c = w[2] * h;
    q[0] = x + a * s + b * z - c * y; q[1] = y + b * s + c * x - a * z; q[2] = z + c * s + a * y - b * x; q[3] = s - a * x - b * y - c * z;
    var n = 1 / Math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]);
    q[0] *= n; q[1] *= n; q[2] *= n; q[3] *= n;
    this.updateR();
  };
  // impuls (kuzov-yer kontakti uchun) va o'sha nuqtadagi effektiv teskari massa
  B.applyImpulse = function (jx, jy, jz, rx, ry, rz) {
    var v = this.v, w = this.w, im = this.im, R = this.R, iI = this.iI;
    v[0] += jx * im; v[1] += jy * im; v[2] += jz * im;
    var tx = ry * jz - rz * jy, ty = rz * jx - rx * jz, tz = rx * jy - ry * jx;
    var a = (R[0] * tx + R[1] * ty + R[2] * tz) * iI[0], b = (R[3] * tx + R[4] * ty + R[5] * tz) * iI[1], c = (R[6] * tx + R[7] * ty + R[8] * tz) * iI[2];
    w[0] += R[0] * a + R[3] * b + R[6] * c; w[1] += R[1] * a + R[4] * b + R[7] * c; w[2] += R[2] * a + R[5] * b + R[8] * c;
  };
  B.invMassAlong = function (nx, ny, nz, rx, ry, rz) {
    var tx = ry * nz - rz * ny, ty = rz * nx - rx * nz, tz = rx * ny - ry * nx, R = this.R, iI = this.iI;
    var a = R[0] * tx + R[1] * ty + R[2] * tz, b = R[3] * tx + R[4] * ty + R[5] * tz, c = R[6] * tx + R[7] * ty + R[8] * tz;
    return this.im + a * a * iI[0] + b * b * iI[1] + c * c * iI[2];
  };
  B.setPose = function (x, y, z, yaw, pitch, roll) {                        // faqat reset/teleport uchun
    // tartib: yaw (Y) -> pitch (Z) -> roll (X); yaw > 0 — o'ngga (heading bilan bir xil belgi)
    var hy = -(yaw || 0) / 2, hp = (pitch || 0) / 2, hr = (roll || 0) / 2;
    var cy = Math.cos(hy), sy = Math.sin(hy), cp = Math.cos(hp), sp = Math.sin(hp), cr = Math.cos(hr), sr = Math.sin(hr);
    var ax = sy * sp, ay = sy * cp, az = cy * sp, aw = cy * cp;             // qy * qz
    var q = this.q;
    q[0] = aw * sr + ax * cr; q[1] = ay * cr + az * sr; q[2] = az * cr - ay * sr; q[3] = aw * cr - ax * sr;
    this.p[0] = x; this.p[1] = y; this.p[2] = z;
    this.v.fill(0); this.w.fill(0); this.F.fill(0); this.T.fill(0);
    this.updateR();
  };
  B.energy = function () {
    var v = this.v, w = this.w, R = this.R, I = this.I;
    var a = R[0] * w[0] + R[1] * w[1] + R[2] * w[2], b = R[3] * w[0] + R[4] * w[1] + R[5] * w[2], c = R[6] * w[0] + R[7] * w[1] + R[8] * w[2];
    return 0.5 * this.m * (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) + 0.5 * (I[0] * a * a + I[1] * b * b + I[2] * c * c);
  };
  P.RigidBody = RigidBody;
})(typeof window !== 'undefined' ? window : globalThis);
