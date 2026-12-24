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
      rideHz: [1.6, 1.65], dampBump: 0.34, dampRebound: 0.55, bumpTravel: 0.095, arb: [0.16, 0.05]
    },
    sport: {
      name: 'Sport RWD', model: 'BMW M5', mass: 1500,
      len: 4.98, wid: 1.90, height: 1.47, wheelbase: 2.982, overhang: 0.862, track: [1.582, 1.582], wheelR: 0.343, wheelW: 0.26, clearance: 0.13,
      comHeight: 0.47, comZ: 0, frontWeight: 0.51, inertia: [1.0, 0.92, 0.95],
      rideHz: [2.1, 2.2], dampBump: 0.38, dampRebound: 0.62, bumpTravel: 0.075, arb: [0.28, 0.20]
    },
    muscle: {
      name: 'Muscle RWD', model: 'BMW M8', mass: 1700,
      len: 4.87, wid: 1.91, height: 1.35, wheelbase: 2.827, overhang: 0.842, track: [1.586, 1.586], wheelR: 0.343, wheelW: 0.26, clearance: 0.14,
      comHeight: 0.53, comZ: 0, frontWeight: 0.54, inertia: [1.05, 1.08, 1.05],
      rideHz: [1.6, 1.55], dampBump: 0.30, dampRebound: 0.50, bumpTravel: 0.100, arb: [0.14, 0.04]
    },
    supercar: {
      name: 'Supercar AWD', model: 'Lamborghini SVJ', mass: 1400,
      len: 4.94, wid: 2.10, height: 1.14, wheelbase: 2.700, overhang: 1.097, track: [1.752, 1.752], wheelR: 0.343, wheelW: 0.32, clearance: 0.10,
      comHeight: 0.40, comZ: 0, frontWeight: 0.43, inertia: [0.95, 0.85, 0.88],
      rideHz: [2.8, 2.9], dampBump: 0.40, dampRebound: 0.68, bumpTravel: 0.055, arb: [0.36, 0.30]
    },
    suv: {
      name: 'SUV AWD', model: 'Mercedes G63', mass: 2200,
      len: 4.87, wid: 1.98, height: 1.97, wheelbase: 2.890, overhang: 0.782, track: [1.644, 1.644], wheelR: 0.377, wheelW: 0.27, clearance: 0.24,
      comHeight: 0.76, comZ: 0, frontWeight: 0.52, inertia: [1.08, 1.05, 1.05],
      rideHz: [1.4, 1.45], dampBump: 0.33, dampRebound: 0.55, bumpTravel: 0.140, arb: [0.12, 0.08]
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
    droopSpeed: 3.5,          // m/s: havoda g'ildirak pastga tushish tezligi
    hullFriction: 0.22, hullRestitution: 0.06
  };

  // yig'ilgan, hisoblab chiqilgan nusxa (asl ma'lumot o'zgarmaydi)
  P.deriveHandling = function (src) {
    var d = {}, k;
    for (k in P.HANDLING_COMMON) d[k] = P.HANDLING_COMMON[k];
    for (k in src) d[k] = src[k];
    var g = P.CONST.gravity, wf = d.frontWeight, L = d.wheelbase;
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
