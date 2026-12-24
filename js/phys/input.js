// ============ VehicleInput — xom kiritishni silliq boshqaruvga aylantirish ============
// veh.raw: { steer -1..1, throttle 0..1, brake 0..1, handbrake 0/1, nitro 0/1, analog } — klaviatura, sensor yoki gamepaddan.
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {};
  function toward(a, b, d) { return a < b ? (a + d < b ? a + d : b) : (a - d > b ? a - d : b); }
  P.toward = toward;
  P.smooth = function (a, b, x) { x = (x - a) / (b - a); x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); };

  P.initVehicleState = function (v) {
    v.raw = { steer: 0, throttle: 0, brake: 0, handbrake: 0, nitro: 0, analog: false, shift: 0 };
    v.in = { steer: 0, throttle: 0, brake: 0, handbrake: 0, nitro: 0 };
    v.dt = { rpm: 800, gear: 1, shiftT: 0, sinceShift: 9, nextGear: 1, revT: 0, cut: 0, torque: 0, manual: false, tcOn: 0, absOn: 0, locked: false };
    v.st = { angle: 0, l: 0, r: 0 };
    v.fr = { vx: 0, vz: 0, speed: 0, beta: 0, betaF: 0, yaw: 0, ax: 0, ay: 0, course: 0, up: 1 };
    v.gripMul = new Float64Array([1, 1]); v.slip = 0; v.escOn = 0; v.draft = 1; v.landT = 0;
    for (var i = 0; i < 4; i++) { var w = v.wheels[i]; w.om = 0; w.ang = 0; w.alpha = 0; w.kappa = 0; w.s = 0; w.fx = 0; w.fy = 0; w.vx = 0; w.vy = 0; w.mu = 0; w.Td = 0; w.Tb = 0; w.Ie = 0; w.bx = 0; w.by = 0; w.steer = 0; w.fwx = 1; w.fwy = 0; w.fwz = 0; w.rx = 0; w.ry = 0; w.rz = 1; }
  };
  P.resetVehicleState = function (v) {
    var r = v.raw, n = v.in, d = v.dt, w; r.steer = r.throttle = r.brake = r.handbrake = r.nitro = r.shift = 0; n.steer = n.throttle = n.brake = n.handbrake = n.nitro = 0;
    d.rpm = v.d.rpm[0]; d.gear = d.nextGear = 1; d.shiftT = d.revT = d.cut = 0; d.sinceShift = 9; v.st.angle = 0; v.gripMul[0] = v.gripMul[1] = 1; v.slip = v.escOn = v.landT = 0; v.fr.ax = v.fr.ay = v.fr.course = 0;
    for (var i = 0; i < 4; i++) { w = v.wheels[i]; w.om = w.alpha = w.kappa = w.s = w.fx = w.fy = w.bx = w.by = w.Td = w.Tb = 0; }
    if (v.drift) P.resetDrift(v);
  };
  // boshlang'ich tezlik (faqat reset/sinov): kuzov va g'ildiraklar birga
  P.setSpeed = function (v, speed) {
    var R = v.body.R, V = v.body.v, d = v.d; V[0] = R[0] * speed; V[1] = R[1] * speed; V[2] = R[2] * speed;
    for (var i = 0; i < 4; i++) v.wheels[i].om = speed / d.wheelR;
    var g = 1; while (g < d.gears.length && speed / d.wheelR * d.gears[g - 1] * d.final * 30 / Math.PI > d.rpm[2] * 0.8) g++; v.dt.gear = v.dt.nextGear = g; v.snap();
  };

  P.stickCurve = function (x, v) { var h = v.fr.speed / 40, e = v.d.analogExpo; if (h > 1) h = 1; return (x < 0 ? -1 : 1) * Math.pow(Math.abs(x), e[0] + (e[1] - e[0]) * h); };
  P.stepInput = function (v, dt) {
    var r = v.raw, n = v.in, d = v.d, D = v.dt, f = v.fr, hs = f.speed / 55; if (hs > 1) hs = 1;
    // rul: klaviatura va sensor — tezlikka bog'liq silliq o'sish; analog (stik) — deyarli to'g'ridan-to'g'ri
    var t = r.steer, back = t === 0 || t * n.steer < 0 || Math.abs(t) < Math.abs(n.steer), rate = r.analog ? d.analogRate * (1 - d.steerSpeedSlow * hs) : d.steerIn * (1 - d.steerSpeedSlow * hs) * (back ? d.steerOut : 1);
    n.steer = toward(n.steer, t, rate * dt);
    // gaz/tormoz: to'xtab turib tormozni ushlab turish -> orqaga; orqaga ketayotib gaz -> tormoz
    var gas = r.throttle, brk = r.brake, rev = D.gear === 0;
    if (!rev && brk > 0.1 && gas < 0.1 && f.vx < 0.6 && f.vx > -2) { D.revT += dt; if (D.revT > d.reverseDelay) { D.gear = D.nextGear = 0; D.shiftT = 0; rev = true; } } else if (!rev) D.revT = 0;
    if (rev && gas > 0.1 && f.vx > -0.6) { D.gear = D.nextGear = 1; D.revT = 0; rev = false; }
    if (rev) { var q = gas; gas = brk; brk = q; }
    n.throttle = toward(n.throttle, gas, (gas > n.throttle ? 9 : 14) * dt);
    n.brake = toward(n.brake, brk, (brk > n.brake ? 11 : 16) * dt);
    n.handbrake = toward(n.handbrake, r.handbrake, 16 * dt);
    n.nitro = toward(n.nitro, r.nitro && gas > 0.2 && !rev ? 1 : 0, dt / d.nitroRamp);
  };

  // kuzovga nisbatan tezliklar (barcha modullar shu yerdan o'qiydi)
  P.stepFrame = function (v, dt) {
    var B = v.body, R = B.R, V = B.v, f = v.fr, l = v.d.axleX[0], vx = V[0] * R[0] + V[1] * R[1] + V[2] * R[2], vz = V[0] * R[6] + V[1] * R[7] + V[2] * R[8], k = 1 - Math.exp(-dt / 0.05);
    f.yaw = -(B.w[0] * R[3] + B.w[1] * R[4] + B.w[2] * R[5]);                 // > 0 — o'ngga
    var ax = (vx - f.vx) / dt - f.yaw * vz, ay = (vz - f.vz) / dt + f.yaw * vx; if (v.steps < 2 || ax > 200 || ax < -200 || ay > 200 || ay < -200) ax = ay = 0;
    f.ax += (ax - f.ax) * k; f.ay += (ay - f.ay) * k;
    f.vx = vx; f.vz = vz; f.speed = Math.sqrt(V[0] * V[0] + V[1] * V[1] + V[2] * V[2]); f.up = R[4];
    var a = vx > 1 ? vx : 1, w = P.smooth(1.5, 5, vx);
    f.beta = Math.atan2(vz, a) * w; f.betaF = Math.atan2(vz + f.yaw * l, a) * w;   // og'irlik markazi va old o'qdagi harakat yo'nalishi
    f.course = f.speed > 3 ? f.ay * Math.cos(f.beta) / f.speed : 0;                // harakat yo'nalishining burilish tezligi
  };
})(typeof window !== 'undefined' ? window : globalThis);
