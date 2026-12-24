// ============ PhysVehicle — qadam tartibi, o'zgarmas 120 Hz, interpolyatsiya ============
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {};
  var hc = { depth: 0, nx: 0, ny: 1, nz: 0, box: -1 }, a3 = new Float64Array(3), v3 = new Float64Array(3);

  function Vehicle(data, world) {
    this.data = data; this.world = world;
    this.setData(data);
    this.acc = 0; this.time = 0; this.steps = 0; this.groundedCount = 0; this.hullHit = 0; this.stepMs = 0;
    this.prevP = new Float64Array(3); this.prevQ = new Float64Array([0, 0, 0, 1]); this.prevVis = new Float64Array(4);
    this.pose = { p: new Float64Array(3), q: new Float64Array([0, 0, 0, 1]), vis: new Float64Array(4) };   // chizish uchun
    this.ext = new Float64Array(3); this.extAtGround = false;    // sinov kuchi (N): poligondagi "surish" tugmalari
    this.nHull = this.d.hull.length / 3;
    this.jn = new Float64Array(this.nHull); this.cp = new Float64Array(this.nHull * 7);
    P.initVehicleState(this); P.initCollision(this);
    this.reset(0, 0, 0);
  }
  var V = Vehicle.prototype;

  // jonli sozlash: ma'lumot o'zgarsa massa/inertsiya/podveska qayta hisoblanadi, holat saqlanadi
  V.setData = function (data) {
    this.data = data; this.d = P.deriveHandling(data);
    if (!this.body) this.body = new P.RigidBody(this.d.mass, this.d.I);
    else for (var i = 0; i < 3; i++) { this.body.m = this.d.mass; this.body.im = 1 / this.d.mass; this.body.I[i] = this.d.I[i]; this.body.iI[i] = 1 / this.d.I[i]; }
    if (!this.wheels) this.wheels = P.makeWheels(this.d);
    else { var w = P.makeWheels(this.d); for (var j = 0; j < 4; j++) { this.wheels[j].x = w[j].x; this.wheels[j].z = w[j].z; } }
  };
  // x, z — dunyo nuqtasi; lift — statik holatdan balandlik (m)
  V.reset = function (x, z, yaw, lift, pitch, roll, groundY) {
    var d = this.d; this.body.setPose(x, (groundY || 0) + d.comHeight + (lift || 0), z, yaw || 0, pitch || 0, roll || 0);
    for (var i = 0; i < 4; i++) { var w = this.wheels[i]; w.c = lift > 0.02 ? 0 : d.x0[w.axle]; w.vis = w.c; w.cv = 0; w.fz = 0; w.grounded = false; }
    if (this.dt) P.resetVehicleState(this);
    this.ext.fill(0); this.acc = 0; this.hullHit = 0; this.snap(); this.interpolate(1);
  };
  V.snap = function () { this.prevP.set(this.body.p); this.prevQ.set(this.body.q); for (var i = 0; i < 4; i++) this.prevVis[i] = this.wheels[i].vis; };

  V.step = function (dt) {
    var B = this.body, d = this.d, e = this.ext;
    P.stepInput(this, dt);
    P.stepFrame(this, dt);
    P.stepSteering(this, dt);
    B.addForce(0, -d.mass * P.CONST.gravity, 0);
    P.stepSuspension(this, dt);
    P.stepDrivetrain(this, dt);
    P.stepTires(this, dt);
    P.stepAero(this, dt);
    P.stepDrift(this, dt);
    P.stepAssists(this, dt);
    if (e[0] || e[1] || e[2]) {
      if (this.extAtGround) for (var i = 0; i < 4; i++) { var w = this.wheels[i], s = w.fz / (d.mass * P.CONST.gravity); if (w.grounded) B.addForceAt(e[0] * s, e[1] * s, e[2] * s, w.px, w.py, w.pz); }
      else B.addForce(e[0], e[1], e[2]);
    }
    B.integrateVel(dt);
    P.advance(this, dt);
    this.time += dt; this.steps++;
  };

  // kuzov qobig'i <-> dunyo: ketma-ket impulslar, past ishqalanish (kuzov ilinib qolmasin)
  V.solveHull = function (dt, sub) {
    var B = this.body, d = this.d, H = d.hull, K = P.CONST, n = this.nHull, cp = this.cp, jn = this.jn, m = 0, i, k;
    if (!sub) this.hullHit = 0;
    for (i = 0; i < n; i++) {
      B.toWorld(a3, H[i * 3], H[i * 3 + 1], H[i * 3 + 2]);
      if (!this.world.pointContact(a3[0], a3[1], a3[2], hc, B.R[4] > 0.6)) continue;
      k = m * 7; cp[k] = a3[0] - B.p[0]; cp[k + 1] = a3[1] - B.p[1]; cp[k + 2] = a3[2] - B.p[2]; cp[k + 3] = hc.nx; cp[k + 4] = hc.ny; cp[k + 5] = hc.nz;
      B.velAt(v3, a3[0], a3[1], a3[2]);
      var vn = v3[0] * hc.nx + v3[1] * hc.ny + v3[2] * hc.nz, push = K.hullBaumgarte * (hc.depth - K.hullSlop) / dt;
      push = push < 0 ? 0 : push > K.hullMaxPush ? K.hullMaxPush : push;
      cp[k + 6] = vn < -1 ? Math.max(push, -d.hullRestitution * vn) : push;       // nishon ajralish tezligi
      if (-vn > this.hullHit) this.hullHit = -vn;
      jn[m] = 0; m++;
    }
    if (!m) return;
    for (var it = 0; it < K.hullIterations; it++) for (i = 0; i < m; i++) {
      k = i * 7; var rx = cp[k], ry = cp[k + 1], rz = cp[k + 2], nx = cp[k + 3], ny = cp[k + 4], nz = cp[k + 5];
      B.velAt(v3, B.p[0] + rx, B.p[1] + ry, B.p[2] + rz);
      var v = v3[0] * nx + v3[1] * ny + v3[2] * nz, j = (cp[k + 6] - v) / B.invMassAlong(nx, ny, nz, rx, ry, rz), old = jn[i];
      jn[i] = old + j > 0 ? old + j : 0; j = jn[i] - old;
      B.applyImpulse(nx * j, ny * j, nz * j, rx, ry, rz);
      B.velAt(v3, B.p[0] + rx, B.p[1] + ry, B.p[2] + rz);
      v = v3[0] * nx + v3[1] * ny + v3[2] * nz;
      var tx = v3[0] - v * nx, ty = v3[1] - v * ny, tz = v3[2] - v * nz, tl = Math.sqrt(tx * tx + ty * ty + tz * tz);
      if (tl > 1e-4) {
        tx /= tl; ty /= tl; tz /= tl;
        var jt = tl / B.invMassAlong(tx, ty, tz, rx, ry, rz) / K.hullIterations, lim = d.hullFriction * jn[i] / K.hullIterations; if (jt > lim) jt = lim;
        B.applyImpulse(-tx * jt, -ty * jt, -tz * jt, rx, ry, rz);
      }
    }
  };

  // kadr: qancha vaqt o'tgan bo'lsa, shuncha o'zgarmas qadam; qoldiq — interpolyatsiya
  V.update = function (frameDt) {
    var K = P.CONST, h = 1 / K.stepHz, n = 0;
    this.acc += frameDt;
    while (this.acc >= h - 1e-9 && n < K.maxStepsPerFrame) { this.snap(); this.step(h); this.acc -= h; n++; }
    if (this.acc >= h) this.acc = 0;
    this.interpolate(this.acc / h);
    return n;
  };
  V.interpolate = function (a) {
    var p = this.pose.p, q = this.pose.q, B = this.body, A = this.prevP, Q = this.prevQ, i, dot = Q[0] * B.q[0] + Q[1] * B.q[1] + Q[2] * B.q[2] + Q[3] * B.q[3], s = dot < 0 ? -1 : 1, n = 0;
    for (i = 0; i < 3; i++) p[i] = A[i] + (B.p[i] - A[i]) * a;
    for (i = 0; i < 4; i++) { q[i] = Q[i] * (1 - a) + B.q[i] * s * a; n += q[i] * q[i]; this.pose.vis[i] = this.prevVis[i] + (this.wheels[i].vis - this.prevVis[i]) * a; }
    n = 1 / Math.sqrt(n); for (i = 0; i < 4; i++) q[i] *= n;
  };
  // qulay o'lchovlar (rad): burilish tekisligiga nisbatan
  V.pitch = function () { return Math.asin(Math.max(-1, Math.min(1, this.body.R[1]))); };
  V.roll = function () { return Math.asin(Math.max(-1, Math.min(1, -this.body.R[7]))); };
  V.speed = function () { var v = this.body.v; return Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]); };
  P.Vehicle = Vehicle;
})(typeof window !== 'undefined' ? window : globalThis);
