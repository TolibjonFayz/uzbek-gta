// ============ O'yinchi mashinasi fizikasi (js/carphysics.js) ============
// Velosiped modeli (old/orqa o'q) — haqiqiy mashina dinamikasining soddalashtirilgan, lekin to'g'ri ko'rinishi:
//  - shina: sirpanish burchagi (slip angle) -> yon kuch, Pacejka egri chizig'i (cho'qqidan keyin pasayadi)
//  - og'irlik ko'chishi: tormozda old yuklanadi (orqa yengil -> "lift-off oversteer"), gazda orqa
//  - ishqalanish doirasi: shina bir vaqtda ham tortib, ham burolmaydi — orqa yuritmada gaz bosilsa orqa sirpanadi
//  - yuritma: RWD / FWD / AWD (haqiqiy mashinalardek); qo'l tormozi orqa g'ildiraklarni bloklaydi
//  - burilish inertsiyasi (I), aerodinamik qarshilik, dumalash qarshiligi
//  - rul: tezlikka bog'liq maks. burchak; rul qo'yilsa g'ildiraklar harakat yo'nalishiga qaytadi (kaster effekti)
// Holat: car.speed (oldinga, m/s), car.lat (yonga, o'ngga +), car.yawRate (rad/s, heading o'sishi), car.steer (rad)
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

  function params(car) {
    if (car._phys) return car._phys;
    var s = car.spec, L2 = s.len / 2;
    var a = Math.max(0.6, L2 - s.ohF);          // og'irlik markazidan old o'qqacha
    var b = Math.max(0.6, L2 - s.ohR);          // ... orqa o'qqacha
    if (driveType(car.name) === 'fwd') { a *= 0.9; b *= 1.1; }   // dvigatel oldida — old og'irroq
    var vol = s.len * s.wid * s.roofH;
    var m = 1150 * vol / 11.2 * (s.service ? 1.7 : 1) * (s.premium ? 1.12 : 1);
    var engine = m * s.accel * 1.25;            // maks. tortish kuchi, N
    var p = {
      a: a, b: b, L: a + b, m: m,
      I: m * a * b * 1.1,                       // burilish inertsiyasi
      h: s.roofH * 0.36,                        // og'irlik markazi balandligi
      mu: 1.0 + G.clamp((s.accel - 7) / 40, -0.08, 0.22),   // shina ilashishi (sport mashinalar yaxshiroq)
      drive: driveType(car.name),
      engine: engine,
      power: engine * s.maxSpeed * 0.36,                         // dvigatel quvvati (W)
      kd: engine * 0.36 / (s.maxSpeed * s.maxSpeed) * 0.85,     // havo qarshiligi: maks. tezlikda muvozanat
      brake: m * GR * 1.0,
      B: 8.5, C: 1.5                            // shina egri chizig'i: cho'qqi ~7°, keyin sirpanish
    };
    car._phys = p;
    return p;
  }

  // Pacejka (soddalashtirilgan): Fy = -D sin(C atan(B alpha))
  function tireLat(alpha, cap, p, C) {
    return -cap * Math.sin(C * Math.atan(p.B * alpha));
  }

  function substep(car, inp, dt, p) {
    var vL = car.speed, vT = car.lat, w = car.yawRate;
    var v = Math.hypot(vL, vT);
    var dir = vL >= 0 ? 1 : -1;

    // ---- rul ----
    var beta = v > 2 ? Math.atan2(vT, Math.abs(vL) + 0.5) : 0;      // kuzov sirpanish burchagi
    // maks. rul burchagi: to'liq rul ~ shinalar chegarasidan biroz o'tadi (haqiqiy mashinalarda tezlikda rul kam buriladi)
    var dmax = G.clamp(p.L * p.mu * GR * 1.15 / Math.max(1, v * v) + 0.045, 0.06, 0.6);
    if (inp.hb) dmax = Math.max(dmax, 0.3);                          // driftda ko'proq rul kerak
    if (car._tcOff > 0 || car.drifting) dmax = Math.max(dmax, Math.min(0.62, Math.abs(beta) + 0.22));   // driftda qarshi rul katta burchakda
    var target = inp.steer * dmax + beta * 0.38 * (1 - 0.7 * Math.abs(inp.steer)) * dir;   // kaster: o'z-o'zidan qarshi rul
    target = G.clamp(target, -0.65, 0.65);
    car.steer += G.clamp(target - car.steer, -4.5 * dt, 4.5 * dt);
    var d = car.steer;

    // ---- yuklar (og'irlik ko'chishi) ----
    var ax = car._ax || 0;
    var Fzf = Math.max(0.15 * p.m * GR, p.m * GR * p.b / p.L - p.m * ax * p.h / p.L);
    var Fzr = Math.max(0.15 * p.m * GR, p.m * GR * p.a / p.L + p.m * ax * p.h / p.L);
    var capF = p.mu * Fzf, capR = p.mu * Fzr;

    // ---- bo'ylama kuchlar ----
    var Fdrive = 0, Fbf = 0, Fbr = 0;
    if (inp.fwd > 0.05 && !inp.noFuel) {
      if (vL > -0.5) Fdrive = inp.fwd * Math.min(p.engine, p.power / Math.max(1, vL));   // quvvat bilan cheklangan (F = P/v)
      else { Fbf = -dir * p.brake * 0.6 * inp.fwd; Fbr = -dir * p.brake * 0.4 * inp.fwd; }   // orqaga ketayotib gaz — tormoz
    } else if (inp.fwd < -0.05) {
      if (vL > 0.5) { Fbf = -p.brake * 0.62 * -inp.fwd; Fbr = -p.brake * 0.38 * -inp.fwd; }
      else if (!inp.noFuel && vL > -8) Fdrive = p.engine * 0.5 * inp.fwd;                      // orqaga yurish
    }
    var Fxf = Fbf, Fxr = Fbr;
    if (inp.hb) {                                                     // qo'l tormozi: orqa g'ildiraklar bloklanadi
      Fxr = -dir * capR * 0.8 * Math.min(1, Math.abs(vL) / 1.5);
      Fdrive = 0;                                                    // qo'l tormozida debriyaj bosiladi (tortish yo'q)
    }
    // traksiya nazorati: tortish kuchi yetakchi o'q imkoniyatining ~80% i bilan cheklanadi (o'z-o'zidan aylanib
    // ketmaydi). Driftda yoki qo'l tormozidan keyin bo'shaydi — orqa yuritmada gaz bilan drift ushlab turiladi.
    // ishqalanish doirasini hisobga oladi: shina burilishga qancha kuch sarflayotgan bo'lsa, tortishga shuncha kam qoladi
    var free = car._tcOff > 0;
    // zaxira bilan: yon yukni 1.35 baravar hisoblaydi -> shina cho'qqidan o'tib ketmaydi
    var fyR = 1.35 * (car._FyR || 0), fyF = 1.35 * (car._FyF || 0);
    var tcR = free ? capR * 1.15 : 0.85 * Math.sqrt(Math.max(0.05 * capR * capR, capR * capR - fyR * fyR));
    var tcF = free ? capF * 1.15 : 0.85 * Math.sqrt(Math.max(0.05 * capF * capF, capF * capF - fyF * fyF));
    // ESC: kuzov sirpana boshlasa gazni kesadi
    var bNow = v > 5 ? Math.atan2(vT, Math.abs(vL) + 0.5) : 0;
    if (!free && Math.abs(bNow) > 0.07) Fdrive *= 0.25;
    if (p.drive === 'rwd') Fxr += Math.min(Fdrive, tcR);
    else if (p.drive === 'fwd') Fxf += Math.min(Fdrive, tcF);
    else { Fxf += Math.min(Fdrive * 0.4, tcF); Fxr += Math.min(Fdrive * 0.6, tcR); }

    // ishqalanish doirasi: tortish kuchi shina imkoniyatidan oshsa — g'ildirak buksovka qiladi
    var spinR = Math.abs(Fxr) > capR * 0.98, spinF = Math.abs(Fxf) > capF * 0.98;
    Fxf = G.clamp(Fxf, -capF * 0.98, capF * 0.98);
    Fxr = G.clamp(Fxr, -capR * 0.98, capR * 0.98);
    var latF = Math.sqrt(Math.max(capF * capF * 0.04, capF * capF - Fxf * Fxf)) * (spinF ? 0.6 : 1);
    var latR = Math.sqrt(Math.max(capR * capR * 0.04, capR * capR - Fxr * Fxr)) * (spinR ? 0.55 : 1);
    if (inp.hb) latR *= 0.4;

    // ---- yon kuchlar (sirpanish burchaklari) ----
    var vx = Math.max(Math.abs(vL), 1.2);
    var af = Math.atan2(vT + w * p.a, vx) - d * dir;
    var ar = Math.atan2(vT - w * p.b, vx);
    var Fyf = tireLat(af, latF, p, 1.5);
    var Fyr = tireLat(ar, latR, p, 1.3);     // orqa shina yumshoqroq egri — mashina barqarorroq

    // ---- qarshiliklar ----
    var Fdrag = -p.kd * vL * Math.abs(vL) - (Math.abs(vL) > 0.1 ? dir * p.m * (0.14 + (inp.fwd <= 0.05 ? 0.55 : 0)) : 0);

    var cd = Math.cos(d), sd = Math.sin(d);
    var Flong = Fxf * cd - Fyf * sd + Fxr + Fdrag;
    var Flat = Fxf * sd + Fyf * cd + Fyr;
    var torque = p.a * (Fyf * cd + Fxf * sd) - p.b * Fyr;

    var aL = Flong / p.m, aT = Flat / p.m;
    // ESC (barqarorlik tizimi): drift rejimidan tashqari kuzov sirpana boshlasa burnini harakat yo'nalishiga tortadi
    if (!free && v > 5) {
      var bb = Math.atan2(vT, Math.abs(vL) + 0.5);
      if (Math.abs(bb) > 0.04) torque += p.I * 22 * (bb - Math.sign(bb) * 0.04) * dir;
    }
    // drift yordami (drift rejimida): burchak ~35° dan oshsa tajribali haydovchidek ushlab turadi — aylanib ketmaydi
    if (free && v > 5) {
      var bd = Math.atan2(vT, Math.abs(vL) + 0.5);
      if (Math.abs(bd) > 0.55) torque += p.I * 16 * (bd - Math.sign(bd) * 0.55) * dir;
    }
    car._FyR = Fyr; car._FyF = Fyf;
    vL += (aL + w * vT) * dt;
    vT += (aT - w * vL) * dt;
    w += torque / p.I * dt;

    // juda sekinda: kinematik model (barqarorlik uchun)
    if (v < 3) {
      var k = 1 - v / 3;
      var wKin = vL * Math.tan(d) / p.L;
      w += (wKin - w) * Math.min(1, k * 12 * dt);
      vT *= 1 - Math.min(1, k * 10 * dt);
    }
    if (Math.abs(vL) < 0.15 && Math.abs(inp.fwd) < 0.05 && Math.abs(vT) < 0.15) { vL = 0; vT = 0; w = 0; }
    if (vL > car.spec.maxSpeed * 1.05) vL = car.spec.maxSpeed * 1.05;

    car.speed = vL; car.lat = vT; car.yawRate = w;
    car.heading += w * dt;
    var ch = Math.cos(car.heading), sh = Math.sin(car.heading);
    car.x += (ch * vL - sh * vT) * dt;
    car.z += (sh * vL + ch * vT) * dt;

    car._ax = car._ax + (aL - car._ax) * Math.min(1, 10 * dt);   // og'irlik ko'chishi uchun (silliqlangan)
    car._ay = aT;
    car.slipF = af; car.slipR = ar;
    car.wheelspin = spinR || spinF;
  }

  // inp: { fwd: -1..1, steer: -1..1, hb: bool, noFuel: bool }
  G.carPhysics = function (car, inp, dt) {
    var p = params(car);
    // qo'l tormozidan keyin 1.5 s traksiya nazorati o'chiq (drift boshlash uchun)
    // gaz bosib drift qilinayotgan bo'lsa — drift rejimi davom etadi
    car._tcOff = inp.hb ? 1.5 : (car.drifting && inp.fwd > 0.3 ? Math.max(car._tcOff || 0, 0.6) : Math.max(0, (car._tcOff || 0) - dt));
    if (car.yawRate === undefined || isNaN(car.yawRate)) car.yawRate = 0;
    if (car.lat === undefined || isNaN(car.lat)) car.lat = 0;
    if (car.steer === undefined) car.steer = 0;
    var n = 4, h = dt / n;
    for (var i = 0; i < n; i++) substep(car, inp, h, p);
    var v = Math.hypot(car.speed, car.lat);
    car.beta = v > 2 ? Math.atan2(car.lat, Math.abs(car.speed) + 0.5) : 0;
    // drift: kuzov 12° dan ko'proq sirpanib ketsa
    car.drifting = Math.abs(car.beta) > 0.21 && v > 8;
    car.tireNoise = Math.max(Math.abs(car.slipR || 0), Math.abs(car.slipF || 0) * 0.8) > 0.16 && v > 6;
    return p;
  };
  G.carDriveType = driveType;
})();
