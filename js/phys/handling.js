// ============ VehicleHandlingData — mashinaning BARCHA fizik sozlamalari shu yerda ============
// Kodda "sehrli son" yo'q: modullar faqat shu ma'lumotni o'qiydi. SI: kg, m, s, N, rad.
// Yangi maydon keyingi bosqichlarda (shina, dvigatel, aero...) o'sha modul bilan birga qo'shiladi.
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {};

  // umumiy (dvigatel darajasidagi) o'zgarmaslar
  P.CONST = {
    gravity: 9.81,
    stepHz: 120,              // fizika qadami
    maxStepsPerFrame: 12,     // sekin qurilmada "o'lim spirali" bo'lmasin (0.1 s dan ortig'i tashlanadi)
    // g'ildirak nurlari: markazdan oldinga/orqaga siljishi (radius ulushida). G'ildirak aylanasi shu nuqtalarda
    // tekshiriladi, shuning uchun bordyurga zinapoyadek emas, aylanib chiqadi
    rayOffsets: [-0.85, -0.5, 0, 0.5, 0.85],
    minGroundCos: 0.35,       // nur normali shundan tikroq bo'lsa — bu devor, yer emas
    ccdStep: 0.2,             // m: bitta ichki siljish shundan oshmaydi
    hullIterations: 6,
    hullBaumgarte: 0.18, hullSlop: 0.01, hullMaxPush: 0.5
  };

  // Geometriya: 3D modeldan o'lchangan (g'ildirak markazlari aynan mos); overhang — old o'qdan old bampergacha. comHeight — og'irlik markazi balandligi (statik holatda).
  // frontWeight — og'irlikning old o'qdagi ulushi. inertia — quti inertsiyasiga ko'paytuvchi [roll, yaw, pitch].
  // rideHz — podveska chastotasi [old, orqa]; dampBump/dampRebound — so'ndirish nisbati (siqilish/ochilish);
  // bumpTravel — statik holatdan yuqoriga yo'l; arb — stabilizator (prujina bikrligi ulushida) [old, orqa].
  P.HANDLING = {
    compact: {
      name: 'Compact FWD', model: 'VW Polo', mass: 1200,
      len: 4.05, wid: 1.75, height: 1.46, wheelbase: 2.552, overhang: 0.831, track: [1.50, 1.50], wheelR: 0.304, wheelW: 0.19, clearance: 0.15,
      comHeight: 0.50, comZ: 0, frontWeight: 0.61, inertia: [1.05, 1.0, 1.0],
      rideHz: [1.6, 1.65], dampBump: 0.34, dampRebound: 0.55, bumpTravel: 0.095, arb: [0.16, 0.05],
      muMax: 1.05, alphaPeak: [9.5, 9.5], gripFront: 0.97, gripRear: 1.06, steerIn: 5.5,
      power: 110, topSpeed: 205, rpm: [850, 5800, 6500], torqueShape: [0.62, 0.95, 1.0, 0.93, 0.80], engineInertia: 0.07,
      gears: [3.45, 2.20, 1.48, 1.03, 0.76], efficiency: 0.91, stallRpm: 2300, shiftTime: 0.22, frontShare: 1.0, lsd: [0.15, 0],
      downforce: [0.02, 0.05], gripDriftBalance: 0.30
    },
    sport: {
      name: 'Sport RWD', model: 'BMW M5', mass: 1500,
      len: 4.98, wid: 1.90, height: 1.47, wheelbase: 2.982, overhang: 0.862, track: [1.582, 1.582], wheelR: 0.343, wheelW: 0.26, clearance: 0.13,
      comHeight: 0.47, comZ: 0, frontWeight: 0.51, inertia: [1.0, 0.92, 0.95],
      rideHz: [2.1, 2.2], dampBump: 0.38, dampRebound: 0.62, bumpTravel: 0.075, arb: [0.28, 0.20],
      muMax: 1.35, alphaPeak: [9.0, 9.5], gripFront: 0.98, gripRear: 1.10, steerIn: 6.5,
      power: 270, topSpeed: 280, rpm: [900, 6600, 7400], torqueShape: [0.60, 0.92, 1.0, 0.98, 0.86], engineInertia: 0.07,
      gears: [3.40, 2.08, 1.55, 1.22, 0.97, 0.78], efficiency: 0.92, stallRpm: 3000, shiftTime: 0.14, frontShare: 0.0, lsd: [0, 0.45],
      downforce: [0.10, 0.18], gripDriftBalance: 0.55
    },
    muscle: {
      name: 'Muscle RWD', model: 'BMW M8', mass: 1700,
      len: 4.87, wid: 1.91, height: 1.35, wheelbase: 2.827, overhang: 0.842, track: [1.586, 1.586], wheelR: 0.343, wheelW: 0.26, clearance: 0.14,
      comHeight: 0.53, comZ: 0, frontWeight: 0.54, inertia: [1.05, 1.08, 1.05],
      rideHz: [1.6, 1.55], dampBump: 0.30, dampRebound: 0.50, bumpTravel: 0.100, arb: [0.14, 0.04],
      muMax: 1.15, alphaPeak: [10.5, 9.5], gripFront: 0.98, gripRear: 1.08, steerIn: 4.6,
      power: 320, topSpeed: 265, rpm: [750, 5700, 6400], torqueShape: [0.82, 1.0, 0.99, 0.90, 0.76], engineInertia: 0.10,
      gears: [3.00, 2.02, 1.45, 1.06, 0.80], efficiency: 0.91, stallRpm: 2600, shiftTime: 0.19, frontShare: 0.0, lsd: [0, 0.60],
      downforce: [0.04, 0.06], gripDriftBalance: 0.80, driftDrive: [0.10, 0.40]
    },
    supercar: {
      name: 'Supercar AWD', model: 'Lamborghini SVJ', mass: 1400,
      len: 4.94, wid: 2.10, height: 1.14, wheelbase: 2.700, overhang: 1.097, track: [1.752, 1.752], wheelR: 0.343, wheelW: 0.32, clearance: 0.10,
      comHeight: 0.40, comZ: 0, frontWeight: 0.43, inertia: [0.95, 0.85, 0.88],
      rideHz: [2.8, 2.9], dampBump: 0.40, dampRebound: 0.68, bumpTravel: 0.055, arb: [0.36, 0.30],
      muMax: 1.50, alphaPeak: [8.0, 8.5], gripFront: 1.0, gripRear: 1.05, steerIn: 8.0,
      power: 450, topSpeed: 340, rpm: [1000, 8100, 8800], torqueShape: [0.58, 0.88, 1.0, 1.0, 0.90], engineInertia: 0.08,
      gears: [3.40, 2.35, 1.78, 1.40, 1.12, 0.92, 0.77], efficiency: 0.84, stallRpm: 3800, shiftTime: 0.09, frontShare: 0.35, lsd: [0.25, 0.45],
      downforce: [0.55, 0.85], gripDriftBalance: 0.35
    },
    suv: {
      name: 'SUV AWD', model: 'Mercedes G63', mass: 2200,
      len: 4.87, wid: 1.98, height: 1.97, wheelbase: 2.890, overhang: 0.782, track: [1.644, 1.644], wheelR: 0.377, wheelW: 0.27, clearance: 0.24,
      comHeight: 0.76, comZ: 0, frontWeight: 0.52, inertia: [1.08, 1.05, 1.05],
      rideHz: [1.4, 1.45], dampBump: 0.33, dampRebound: 0.55, bumpTravel: 0.140, arb: [0.12, 0.08],
      muMax: 1.00, alphaPeak: [11.5, 11.5], gripFront: 0.96, gripRear: 1.12, steerIn: 4.2, forceHeight: [0.0, 0.0],
      power: 220, topSpeed: 225, rpm: [700, 5200, 5900], torqueShape: [0.85, 1.0, 0.98, 0.88, 0.75], engineInertia: 0.20,
      gears: [3.70, 2.25, 1.52, 1.12, 0.86, 0.70], efficiency: 0.84, stallRpm: 2300, shiftTime: 0.32, frontShare: 0.45, lsd: [0.20, 0.30],
      downforce: [0.0, 0.0], gripDriftBalance: 0.30
    }
  };
  // hammasiga umumiy podveska qiymatlari (har preset ustidan yozishi mumkin)
  P.HANDLING_COMMON = {
    bumpStopZone: 0.18,       // yo'lning oxirgi 18% ida bosqichma-bosqich qotadigan tirak
    bumpStopRate: 14,         // tirak bikrligi (prujinaga nisbatan)
    bumpStopMax: 3.6,         // tirak kuchining chegarasi (statik yukka nisbatan)
    bumpStopReturn: 0.20,     // tirak qaytishda beradigan kuch ulushi: rezina energiyani yutadi, otib yubormaydi
    damperKnee: 0.32,         // m/s: shundan tez harakatda amortizator "ochiladi" (bordyur zarbasi yumshaydi)
    damperHigh: 0.30,         // tizzadan keyingi so'ndirish ulushi: siqilishda
    damperHighReb: 0.75,      // ... ochilishda (kuzovni ushlab qoladi)
    maxLoadFactor: 6.5,       // bitta g'ildirak yuki chegarasi (statik yukka nisbatan)
    tireLag: 0.006,           // s: shinaning tik elastikligi (nur sakrashini silliqlaydi)
    roughHeight: 0.009,       // m: shag'al/tuproq notekisligi (yuza g'adir-budurligiga ko'paytiriladi)
    slipstream: 0.28,         // oldingi mashina ortida havo qarshiligi shuncha kamayadi
    droopSpeed: 3.5,          // m/s: havoda g'ildirak pastga tushish tezligi
    // --- shina (4-bo'lim) ---
    muSlide: 0.82,            // to'liq sirpanishdagi ilashish / eng katta ilashish
    slideAt: 3.0,             // birlashgan sirpanish s shu qiymatga yetganda to'liq sirpanish
    brakeGrip: 1,             // tormozda bo'ylama ilashish ko'paytuvchisi (shahar mashinalarida > 1)
    kappaPeak: 0.12,          // bo'ylama sirpanish cho'qqisi
    loadSens: 0.045,           // yuk ortganda ilashish koeffitsiyentining pasayishi
    relaxLen: 0.30,           // m: yon kuch shuncha yo'lda to'planadi
    vMin: 3.0, wheelSub: 4,   // past tezlik chegarasi; g'ildirak aylanishi uchun ichki qadamlar
    wheelInertia: 1.3,        // kg·m² (shina + disk)
    staticHz: 5, staticDamp: 0.7, staticV: [0.8, 3.0],   // to'xtash/turish prujinasi va aralashish tezligi (m/s)
    forceHeight: [0.12, 0.05],                           // kuch qo'yish nuqtasi yerdan ko'tarilishi (og'irlik markazi ulushi): [yon, bo'ylama]
    // --- rul ---
    steerCurve: [[0, 35], [50, 25], [100, 15], [200, 6], [300, 4]],   // km/soat -> daraja
    steerOut: 1.7,            // markazga qaytish tezligi / burish tezligi
    analogRate: 14,           // stik/joystik ortidan ergashish tezligi (1/s)
    analogExpo: [1.45, 1.45], // stik egri chizig'i: past / yuqori tezlikda (katta = markazda yumshoqroq)
    steerSpeedSlow: 0.35,     // yuqori tezlikda burish tezligi shuncha kamayadi
    slipAim: 0.95,            // to'liq burishda old shina sirpanishi (cho'qqi ulushida)
    counterSteer: 0.5, counterFrom: 4, steerLock: 42,    // qarshi rul yordami, daraja
    ackermann: 0.7,
    // --- tormoz, transmissiya ---
    brakeG: 1.75, brakeBias: 0.62, rearValve: 0.90, handbrakeG: 1.3,      // tormoz kuchi (g), old ulushi
    engineBrake: 0.16,        // gaz qo'yib yuborilganda eng katta momentning ulushi
    shiftUp: [0.55, 0.965], shiftDown: [0.26, 0.52], shiftHold: 0.35, reverseGear: 3.4, reverseDelay: 0.22, reverseMax: 0.55,
    converter: 1.25,          // turgan joydan momentni ko'paytirish (gidrotransformator)
    nitroTorque: 0.45, nitroGrip: 0.06, nitroRamp: 0.35,
    // --- yordamchilar --- (0..1)
    abs: 1, tc: 0.7, esc: 0.6, driftAssist: 1,
    // --- drift (8-bo'lim) --- umumiy slayder: gripDriftBalance (0 — ilashish, 1 — drift)
    driftAuto: 1,             // 1 — har usulda kiradi; 0 — faqat qo'l tormozi (Drift tugmasi) bilan
    driftMinSpeed: 45, driftTapMax: 0.50, driftExit: 0.45,
    driftGrip: [0.85, 0.72],  // drift paytida orqa yon ilashish: balans 0 -> 1
    driftAngle: [13, 30, 44], // qarshi rul / rul markazda / to'liq ichkariga, daraja
    driftDrive: [0.18, 0.72], // driftda tortish kuchi ulushi: gaz 0 -> to'liq (gaz bilan chiziqni boshqarish)
    driftKp: 3.2, driftKr: 9, driftCap: 5.5,             // burchak xatosi -> burilish tezligi -> moment (cheklov rad/s²)
    // --- havo, qo'nish, ag'darilish ---
    airControl: 1.0, landSoft: 0.18, flipTorque: 11,
    // --- to'qnashuv ---
    glanceTan: 0.466,         // tan 25°: shundan yotiq urilish — ishqalanib o'tish
    wallRestitution: 0.12, wallFriction: 0.04, wallFrictionHard: 0.30, wallYaw: 0.35,
    damagePower: 0.62, damagePull: 3.2,                  // to'liq shikastda quvvat yo'qolishi va rul tortishi (daraja)
    hullFriction: 0.22, hullRestitution: 0.06
  };

  // yordamchi rejimlar: Casual / Balanced / Pro
  P.ASSISTS = {
    casual: { abs: 1, tc: 1, esc: 1, counterSteer: 0.7, driftAssist: 1 },
    balanced: { abs: 1, tc: 0.7, esc: 0.6, counterSteer: 0.5, driftAssist: 1 },
    pro: { abs: 0, tc: 0, esc: 0, counterSteer: 0, driftAssist: 0 }
  };
  // yig'ilgan, hisoblab chiqilgan nusxa (asl ma'lumot o'zgarmaydi)
  P.deriveHandling = function (src) {
    var d = {}, k;
    for (k in P.HANDLING_COMMON) d[k] = P.HANDLING_COMMON[k];
    for (k in src) d[k] = src[k];
    var g = P.CONST.gravity, wf = d.frontWeight, L = d.wheelbase;
    // shina, dvigatel
    var rad = Math.PI / 180; d.aPk = [d.alphaPeak[0] * rad, d.alphaPeak[1] * rad];
    var rp = d.rpm, sh = d.torqueShape, peak = 0;                       // moment egri chizig'i: 0..redline bo'ylab 5 nuqta
    d.torqueAt = function (rpm) { var u = (rpm - rp[0]) / (rp[2] - rp[0]) * 4, i = u < 0 ? 0 : u >= 4 ? 3 : u | 0, t = u - i; t = t < 0 ? 0 : t > 1 ? 1 : t; return d.tq * (sh[i] + (sh[i + 1] - sh[i]) * t); };
    d.tq = 1; for (var n = rp[0]; n <= rp[2]; n += 25) { var pw = d.torqueAt(n) * n; if (pw > peak) { peak = pw; d.rpmPeak = n; } }
    d.tq = d.power * 1000 / (peak * Math.PI / 30);                       // eng katta quvvat aynan `power` kVt bo'ladi
    var vt = d.topSpeed / 3.6, top = d.gears[d.gears.length - 1];
    d.final = d.rpmPeak * Math.PI / 30 * d.wheelR / (vt * top);          // oxirgi uzatmada eng katta quvvat = maksimal tezlik
    d.dragK = (d.power * 1000 * d.efficiency / vt - 0.012 * d.mass * g) / (vt * vt);   // 0.5·rho·CdA: tezlik chegarasi shundan O'ZI chiqadi
    d.axleX = [L * (1 - wf), -L * wf];                                   // og'irlik markazidan o'qlargacha
    var sx = d.len, sy = d.height - d.clearance, sz = d.wid, m12 = d.mass / 12;
    d.I = [m12 * (sy * sy + sz * sz) * d.inertia[0], m12 * (sx * sx + sz * sz) * d.inertia[1], m12 * (sx * sx + sy * sy) * d.inertia[2]];
    d.corner = [d.mass * wf / 2, d.mass * (1 - wf) / 2];                // burchak massasi
    d.kSpring = []; d.cBump = []; d.cReb = []; d.x0 = []; d.cMax = []; d.kArb = []; d.fzStatic = []; d.hubY0 = [];
    for (var a = 0; a < 2; a++) {
      var w = 2 * Math.PI * d.rideHz[a], ks = d.corner[a] * w * w;
      d.kSpring.push(ks);
      d.cBump.push(2 * d.dampBump * Math.sqrt(ks * d.corner[a]));
      d.cReb.push(2 * d.dampRebound * Math.sqrt(ks * d.corner[a]));
      d.x0.push(d.corner[a] * g / ks);                                   // statik siqilish
      d.cMax.push(d.x0[a] + d.bumpTravel);
      d.kArb.push(ks * d.arb[a]);
      d.fzStatic.push(d.corner[a] * g);
      d.hubY0.push(d.wheelR - d.comHeight - d.x0[a]);                    // to'liq ochilganda gupchak (lokal y)
    }
    // kuzov quti-qobig'i: burchaklar + qirra o'rtalari (lokal, og'irlik markaziga nisbatan)
    var xf = d.axleX[0] + d.overhang, xr = xf - d.len, yb = d.clearance - d.comHeight, yt = d.height - d.comHeight, z = d.wid / 2 - 0.04;
    var pts = [], xs = [xf - 0.06, (xf + xr) / 2, xr + 0.06];
    xs.forEach(function (x) { [-z, z].forEach(function (zz) { pts.push(x, yb + (x === xs[1] ? 0 : 0.05), zz); }); });
    var tx = d.len * 0.24, tz = z * 0.78, xm = (xf + xr) / 2 - d.len * 0.04;
    [xm - tx, xm + tx].forEach(function (x) { [-tz, tz].forEach(function (zz) { pts.push(x, yt, zz); }); });      // tom
    [xs[0], xs[2]].forEach(function (x) { [-z, z].forEach(function (zz) { pts.push(x, (yb + yt) * 0.5 + 0.05, zz); }); });   // bamper usti
    d.hull = new Float64Array(pts);
    return d;
  };
})(typeof window !== 'undefined' ? window : globalThis);
