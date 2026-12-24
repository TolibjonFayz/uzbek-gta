// ============ O'yinchi mashinasi fizikasi v3 — Need for Speed uslubi (js/carphysics.js) ============
// Simulyator emas, "haydash zavqi" modeli. Ikki holat bor, ular orasida silliq o'tiladi:
//   ILASHISH — rul to'g'ridan-to'g'ri burilish tezligini (yaw) beradi: sekinda g'ildirak geometriyasi,
//              tezda shina imkoniyati cheklaydi. Tezlik vektori kuzov ortidan tez ergashadi.
//   DRIFT    — kuzov burchagi (beta) boshqariladigan kattalik: rul burilish tomonga = burchak ochiladi,
//              rul teskari = yopiladi va mashina to'g'rilanadi, to'liq teskari = narigi tomonga oshadi.
//              Gaz driftni ushlab turadi, qo'yib yuborilsa mashina o'zi tekislanadi. Aylanib ketmaydi.
// Driftga kirish: 1) qo'l tormozi + rul; 2) burilishda tormozni bir bosib, yana gaz; 3) kuchli orqa/to'liq
// yuritmali mashinada past tezlikda to'liq gaz + to'liq rul.
// Holat: car.speed (oldinga, m/s), car.lat (yonga, o'ngga +), car.yawRate (rad/s), car.steer (g'ildirak, rad),
//        car.gear (0 = orqaga, 1..), car.rpm (0..1), car.beta (kuzov sirpanishi), car.drifting.
// O'lchash: node tools/test-physics.js
window.G = window.G || {};

(function () {
  var GR = 9.81;

  // yuritma turi: haqiqiy mashinalar bo'yicha
  var RWD = /BMW M5|BMW M8|Mercedes E200|Mercedes S500|Mercedes Maybach|DeLorean|Mazda AZ-1|Tahoe|Damas|Betonovoz|Fura|Tez yordam/;
  var AWD = /Audi|G63|Lamborghini|BMW X7|Touareg|Traverse/;
  function driveType(name) {
    if (AWD.test(name)) return 'awd';
    if (RWD.test(name)) return 'rwd';
    return 'fwd';
  }

  // spec.accel -> 0-100 km/soat vaqti (soniya)
  var T100 = [[3.5, 21], [4.5, 13.5], [5.5, 11.5], [7, 9.6], [8, 8.6], [9.5, 7.3], [10.5, 6.6], [12, 5.6], [13, 4.9], [14, 4.3], [15, 3.8], [16, 3.4], [19, 2.8]];
  function table(t, x) {
    if (x <= t[0][0]) return t[0][1];
    for (var i = 1; i < t.length; i++) if (x <= t[i][0]) return G.lerp(t[i - 1][1], t[i][1], (x - t[i - 1][0]) / (t[i][0] - t[i - 1][0]));
    return t[t.length - 1][1];
  }

  function params(car) {
    if (car._phys) return car._phys;
    var s = car.spec, vm = s.maxSpeed, V100 = 27.78;
    var truck = s.wheelR >= 0.45, suv = s.type === 'suv', van = s.type === 'van';
    var a = Math.max(0.6, s.len / 2 - s.ohF), b = Math.max(0.6, s.len / 2 - s.ohR);
    // dvigatel: v1 gacha o'zgarmas tortish (a0), keyin o'zgarmas quvvat (P/v) — haqiqiy mashinadek so'nib boradi
    var v1 = vm * 0.30, t = table(T100, s.accel);
    var a0 = v1 >= V100 ? V100 / t : (v1 + (V100 * V100 - v1 * v1) / (2 * v1)) / t;
    a0 *= 1.30;                                           // havo qarshiligi va uzatma almashishi hisobiga
    var P = a0 * v1, roll = 0.18;
    var sport = G.clamp((s.accel - 6) / 11, 0, 1);        // 0 — shahar mashinasi, 1 — superkar
    var p = {
      a: a, b: b, L: a + b, drive: driveType(car.name),
      a0: a0, P: P, v1: v1, vm: vm, roll: roll,
      kd: (P / vm - roll) / (vm * vm),                    // maks. tezlikda muvozanat
      brake: truck ? 7.2 : van ? 10.0 : G.lerp(11.2, 14.2, sport) - (suv ? 0.6 : 0),
      grip: truck ? 6.6 : van ? 10.2 : G.lerp(12.2, 17.2, sport) - (suv ? 1.6 : 0),   // yon tezlanish chegarasi, m/s^2
      resp: truck ? 3.4 : van ? 6.2 : G.lerp(7.4, 10.0, sport) - (suv ? 1.2 : 0),     // rulga javob tezligi, 1/s
      lock: truck ? 0.60 : 0.62,                          // to'liq rul burchagi
      gears: s.accel >= 12 ? 7 : s.accel >= 8 ? 6 : 5,
      shift: s.accel >= 12 ? 0.09 : 0.20,                 // uzatma almashish vaqti
      driftMul: truck ? 0.45 : driveType(car.name) === 'fwd' ? 0.80 : suv || van ? 0.88 : 1
    };
    // uzatmalarning yuqori tezliklari: pastlari qisqa, yuqorilari uzun
    p.vg = [];
    for (var i = 1; i <= p.gears; i++) p.vg.push(vm * 1.04 * (0.12 + 0.88 * Math.pow(i / p.gears, 1.15)));
    car._phys = p;
    return p;
  }

  function approach(x, target, step) { return x < target ? Math.min(target, x + step) : Math.max(target, x - step); }
  function wrap(a) { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; }

  // ---------- klaviatura/joystik -> silliq pedal va rul ----------
  function smoothInputs(car, inp, dt) {
    var V = Math.abs(car.speed);
    var s = car._st || 0, t = G.clamp(inp.steer, -1, 1);
    // tezlik oshgani sari rul sekinroq yig'iladi (tugmani bir turtish — kichik tuzatish)
    var on = G.lerp(9.0, 4.6, G.clamp(V / 55, 0, 1)), off = 10.0;
    var rate = Math.abs(t) < 0.02 ? off : t * s < 0 ? on + off : on;    // teskari tomonga — tezroq
    if (car._dr) rate = Math.max(rate, 8.0);                            // driftda qo'l chaqqon
    car._st = approach(s, t, rate * dt);
    var thr = inp.noFuel ? 0 : Math.max(0, inp.fwd), br = Math.max(0, -inp.fwd);
    car._th = approach(car._th || 0, thr, (thr > (car._th || 0) ? 7 : 10) * dt);
    car._br = approach(car._br || 0, br, (br > (car._br || 0) ? 9 : 14) * dt);
  }

  // ---------- uzatmalar qutisi: tortish koeffitsiyenti, rpm ----------
  function gearbox(car, p, V, thr, dt) {
    var g = G.clamp(car.gear || 1, 1, p.gears), top = p.vg[g - 1];
    if (car._shT > 0) car._shT -= dt;
    else {
      var up = thr > 0.7 ? 0.97 : 0.62 + thr * 0.3;
      if (g < p.gears && V > top * (car._dr ? 1.02 : up)) { g++; car._shT = car._dr ? 0 : p.shift; }
      else if (g > 1 && V < p.vg[g - 2] * (thr > 0.7 ? 0.84 : 0.55)) { g--; car._shT = p.shift * 0.5; }
    }
    car.gear = g;
    var r = V / p.vg[g - 1];
    if (car.wheelspin) r = Math.max(r, 0.8);
    if (car._dr) r = Math.max(r + 0.12, 0.62 + 0.3 * thr);
    r = G.clamp(r, 0.14 + thr * 0.12, 1.02);
    car.rpm += (r - car.rpm) * Math.min(1, (car._shT > 0 ? 22 : 13) * dt);
    if (car._shT > 0) return 0.25;                                    // almashish: tortish uziladi (yengil turtki)
    return 1.06 - 0.55 * Math.pow(r - 0.70, 2);                       // moment egri chizig'i (cho'qqi ~70% aylanishda)
  }

  function engineAccel(p, V) { return Math.min(p.a0, p.P / Math.max(1, V)); }

  function startDrift(car, dir) { car._dr = dir; car._drT = 0; car._bv = car._bv || 0; }

  function substep(car, inp, dt, p) {
    var vL = car.speed, vT = car.lat, V = Math.hypot(vL, vT);
    var s = car._st, thr = car._th, br = car._br, hb = inp.hb;
    var S = (s < 0 ? -1 : 1) * Math.pow(Math.abs(s), 1.25);           // markaz yaqinida nozik
    var beta = V > 1.5 && vL > 0 ? Math.atan2(-vT, vL) : 0;           // + : burni harakatdan o'ngda
    var w = car.yawRate, aL;

    // ==================== ORQAGA / JUDA SEKIN ====================
    var back = br > 0.05 && vL < 0.6 && !inp.noFuel;
    if (vL < -0.05 || back) {
      car._dr = 0;
      if (thr > 0.05 && vL < -0.3) aL = p.brake * thr;
      else if (back) aL = vL > -13 ? -4.8 * br * (1 + vL / 16) : 0;
      else aL = -vL * 1.4 + (hb ? 9 : 0);
      vL += aL * dt;
      if (aL > 0 && vL > 0 && !(thr > 0.05)) vL = 0;
      w += (vL * Math.tan(S * p.lock) / p.L - w) * (1 - Math.exp(-9 * dt));
      vT *= Math.exp(-9 * dt);
      car.gear = 0; car.rpm = G.clamp(0.18 + Math.abs(vL) / 16, 0, 0.8);
      car.wheelspin = false;
      return finish(car, vL, vT, w, aL, dt, p);
    }

    var kGear = gearbox(car, p, V, thr, dt);
    var aE = engineAccel(p, V) * thr * kGear;
    var drag = p.kd * V * V + p.roll + (1 - thr) * (0.5 + 0.5 * G.clamp(V / 20, 0, 1)) * (V > 0.3 ? 1 : V / 0.3);

    // ==================== DRIFTGA KIRISH ====================
    if (!car._dr && vL > 7.5) {
      var as = Math.abs(s), D = s < 0 ? -1 : 1;
      if (hb && as > 0.25) startDrift(car, D);
      else if (car._flick > 0 && thr > 0.5 && as > 0.6 && V > 12) { startDrift(car, D); car._flick = 0; }
      else if (p.drive !== 'fwd' && thr > 0.9 && as > 0.9 && V < 21 && aE > p.grip * (p.drive === 'rwd' ? 0.42 : 0.52)) {
        car._pow = (car._pow || 0) + dt;
        if (car._pow > 0.55) { startDrift(car, D); car._pow = 0; }
      } else car._pow = 0;
    }

    // ==================== DRIFT ====================
    if (car._dr) {
      car._drT += dt;
      var d = car._dr, into = s * d;                                   // +1 burilish tomonga, -1 teskari rul
      // beta nishoni: neytral 24°, to'liq rul 42°, to'liq teskari rul narigi tomonga o'tadi
      var bt = into >= 0 ? 0.42 + 0.32 * into : 0.42 + 0.78 * into;
      // rul qo'yib yuborilsa mashina yarim soniyada o'zi to'g'rilanadi
      car._neu = Math.abs(s) < 0.22 && !hb ? (car._neu || 0) + dt : 0;
      bt *= 1 - G.clamp((car._neu - 0.12) / 0.5, 0, 1);
      bt *= p.driftMul * (hb ? 1.22 : 0.30 + 0.70 * thr) * G.clamp((V - 4) / 7, 0.2, 1);
      if (car._drT < 0.45) bt = Math.max(bt, 0.36 * p.driftMul * Math.max(0, into));   // boshlanishda orqa dadil chiqadi
      bt *= d;
      var om = hb ? 5.6 : bt * d < beta * d ? 5.2 : 4.4;               // yopilishi ochilishidan tezroq
      car._bv += (om * om * (bt - beta) - 2 * 0.86 * om * car._bv) * dt;
      beta += car._bv * dt;
      beta = G.clamp(beta, -1.05, 1.05);
      // yo'l egriligi: burchak qancha ochiq va rul qancha burilgan bo'lsa, shuncha buriladi
      var hold = G.clamp(Math.abs(beta) / 0.35, 0, 1);
      var ap = p.grip * (0.30 + 0.38 * hold + 0.26 * into) * (hb ? 0.72 : 1);
      var wp = d * G.clamp(ap, 0, p.grip) / Math.max(V, 5);
      // tezlik: gaz ushlab turadi, sirpanish yeydi
      var scrub = p.grip * Math.abs(Math.sin(beta)) * 0.36;
      aL = Math.min(aE, p.grip * 0.62) * Math.cos(beta) - scrub - drag - br * p.brake * 0.7 - (hb ? p.grip * 0.26 : 0);
      V = Math.max(0, V + aL * dt);
      w = wp + car._bv;
      vL = V * Math.cos(beta); vT = -V * Math.sin(beta);
      // yo'nalish oshib o'tdimi (bir driftdan ikkinchisiga)
      if (beta * d < -0.06) car._dr = -d;
      // chiqish
      if (V < 5.5 || (car._drT > 0.35 && !hb && Math.abs(beta) < 0.12 && Math.abs(s) < 0.6)
          || (car._drT > 0.6 && !hb && thr < 0.1 && Math.abs(beta) < 0.16)) { car._dr = 0; car._bv = 0; w = wp * 0.8; }
      car.wheelspin = thr > 0.3 && p.drive !== 'fwd';
      car._grw = 0;
      return finish(car, vL, vT, w, aL, dt, p, wp * V);
    }

    // ==================== ILASHISH ====================
    // tortish shinadan oshsa — start buksovkasi
    var cap = GR * (p.drive === 'awd' ? 1.15 : p.drive === 'rwd' ? 0.98 : 0.86);
    car.wheelspin = thr > 0.9 && vL < 9 && aE > cap * 0.72 && p.a0 > 6;
    aL = Math.min(aE, cap) - drag;
    if (br > 0) aL -= p.brake * br * (V < 2 ? 0.6 : 1);
    if (hb) aL -= 6.5;
    // burilishda shina kuchi bo'linadi: tormoz + rul birga ishlaydi, lekin ikkalasi ham biroz kamayadi (ABS)
    var use = G.clamp(Math.abs(w * V) / p.grip, 0, 1);
    if (aL < 0) aL *= 1 - 0.22 * use; else aL *= 1 - 0.30 * use;
    aL -= 0.07 * Math.abs(w * V);                                     // burilish tezlikni ozgina yeydi

    var grip = p.grip * (br > 0.2 ? 1.06 : 1) * (p.drive === 'fwd' && thr > 0.8 ? 0.95 : 1);
    var wKin = Math.abs(vL * Math.tan(S * p.lock) / p.L), wMax = Math.abs(S) * grip / Math.max(V, 1);
    var wd = wKin * wMax === 0 ? 0 : 1 / Math.pow(Math.pow(1 / wKin, 5) + Math.pow(1 / wMax, 5), 0.2);   // ikki chegaraning silliq minimumi
    if (S < 0) wd = -wd;
    var k = p.resp * (1 - 0.28 * G.clamp(V / 80, 0, 1)) * (br > 0.2 ? 1.15 : 1);
    if (Math.abs(wd) < Math.abs(w)) k *= 1.25;                        // rul qo'yilganda tez tekislanadi
    // vazn hissi: yaw birdan emas, ikki bosqichda yig'iladi
    car._grw = (car._grw || 0) + (wd - (car._grw || 0)) * (1 - Math.exp(-k * 4.0 * dt));
    w += (car._grw - w) * (1 - Math.exp(-k * 3.0 * dt));
    // tezlik vektori kuzov ortidan ergashadi (yengil tashqariga sirpanish ko'rinadi)
    var aT = G.clamp(-vT * 11, -p.grip * 1.5, p.grip * 1.5);
    var nL = vL + (aL + w * vT) * dt;
    vT += (aT - w * vL) * dt;
    vL = nL;
    if (vL < 0) { vL = 0; }
    if (vL < 0.12 && thr < 0.05) { vL = 0; vT = 0; w = 0; car._grw = 0; }
    finish(car, vL, vT, w, aL, dt, p, w * V);
  }

  function finish(car, vL, vT, w, aL, dt, p, aLat) {
    var vm = car.spec.maxSpeed * 1.03;
    if (vL > vm) vL = vm;
    car.speed = vL; car.lat = vT; car.yawRate = w;
    car.heading += w * dt;
    var ch = Math.cos(car.heading), sh = Math.sin(car.heading);
    car.x += (ch * vL - sh * vT) * dt;
    car.z += (sh * vL + ch * vT) * dt;
    car._ax = (car._ax || 0) + (aL - (car._ax || 0)) * Math.min(1, 12 * dt);   // kuzov sho'ng'ishi/cho'kishi uchun
    car._ay = aLat || 0;
  }

  // inp: { fwd: -1..1, steer: -1..1, hb: bool, noFuel: bool }
  G.carPhysics = function (car, inp, dt) {
    var p = params(car);
    ['yawRate', 'lat', 'steer', 'rpm', '_dr', '_bv'].forEach(function (k) { if (!isFinite(car[k])) car[k] = 0; });
    if (Math.abs(car.speed) < 0.05 && Math.abs(inp.fwd) < 0.05) { car._grw = 0; car._dr = 0; }
    smoothInputs(car, inp, dt);
    // "tormoz turtkisi": qisqa tormozdan keyin gaz — driftga kirish oynasi (0.5 s)
    if (inp.fwd < -0.3 && car.speed > 11) { car._brT = (car._brT || 0) + dt; if (car._brT > 0.05) car._flick = 0.5; }
    else { car._brT = 0; car._flick = Math.max(0, (car._flick || 0) - dt); }
    var n = Math.max(2, Math.ceil(dt * 120)), h = dt / n;
    for (var i = 0; i < n; i++) substep(car, inp, h, p);
    var V = Math.hypot(car.speed, car.lat);
    car.beta = V > 2 ? Math.atan2(car.lat, Math.abs(car.speed) + 0.5) : 0;
    // old g'ildiraklar: ilashishda rul burchagi, driftda harakat yo'nalishiga qaraydi (teskari rul ko'rinadi)
    var vis = car._dr ? G.clamp(-Math.atan2(-car.lat, Math.max(1, car.speed)) + car._st * 0.22, -0.65, 0.65)
      : car._st * G.lerp(p.lock, 0.13, G.clamp((V - 4) / 38, 0, 1));
    car.steer += (vis - car.steer) * Math.min(1, 16 * dt);
    car.drifting = Math.abs(car.beta) > 0.20 && V > 7;
    car.tireNoise = !!car._dr || (V > 9 && Math.abs(car.yawRate * V) > p.grip * 0.93);
    return p;
  };

  // devorga urilish: tezlik devor bo'ylab saqlanadi, unga tik qismi so'ndiriladi. Qaytadi: urilish kuchi (m/s)
  G.carWallHit = function (car, dx, dz) {
    var l = Math.hypot(dx, dz);
    if (l < 1e-5) return 0;
    var nx = dx / l, nz = dz / l, ch = Math.cos(car.heading), sh = Math.sin(car.heading);
    var vx = ch * car.speed - sh * car.lat, vz = sh * car.speed + ch * car.lat, vn = vx * nx + vz * nz;
    if (vn >= 0) return 0;
    vx -= 1.22 * vn * nx; vz -= 1.22 * vn * nz;                         // 22% qaytish
    var f = 1 - Math.min(0.5, 0.02 * -vn);                              // ishqalanish
    vx *= f; vz *= f;
    // tumshuq devor bo'ylab burilib ketadi (qadalib qolmaydi)
    var tx = -nz, tz = nx;
    if (tx * ch + tz * sh < 0) { tx = -tx; tz = -tz; }
    var da = wrap(Math.atan2(tz, tx) - car.heading);
    if (car.speed > 2 && Math.abs(da) < 1.0) car.heading += da * Math.min(0.30, 0.03 * -vn + 0.04);
    ch = Math.cos(car.heading); sh = Math.sin(car.heading);
    car.speed = ch * vx + sh * vz; car.lat = -sh * vx + ch * vz;
    car.yawRate *= 0.6; car._grw = car.yawRate;
    if (-vn > 5) { car._dr = 0; car._bv = 0; }
    return -vn;
  };
  G.carDriveType = driveType;
})();
