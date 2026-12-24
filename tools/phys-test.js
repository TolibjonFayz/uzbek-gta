// Yangi fizikaning avtomatik testlari (brauzersiz):  node --expose-gc tools/phys-test.js [phase]
// Har test haqiqiy raqamni o'lchaydi va talab bilan solishtiradi; birortasi yiqilsa chiqish kodi 1.
const fs = require('fs'), path = require('path'), vm = require('vm');
const DIR = path.join(__dirname, '..', 'js', 'phys');
globalThis.G = {};
['handling', 'body', 'world', 'suspension', 'vehicle', 'track'].forEach(f => vm.runInThisContext(fs.readFileSync(path.join(DIR, f + '.js'), 'utf8'), { filename: f + '.js' }));
const P = G.Phys, NAMES = Object.keys(P.HANDLING), H = 1 / P.CONST.stepHz, D2R = Math.PI / 180, g = P.CONST.gravity;
let fails = 0, only = process.argv[2];
const f = (v, n = 2) => (typeof v === 'number' ? v.toFixed(n) : String(v));
function check(name, ok, info) { if (!ok) fails++; console.log((ok ? '  OK   ' : '  XATO ') + name.padEnd(12) + info); }
const flat = () => new P.World('asphalt');
const mk = (n, w, over) => new P.Vehicle(Object.assign({}, P.HANDLING[n], over || {}), w || flat());
const run = (v, t, cb) => { for (let i = 0, n = Math.round(t / H); i < n; i++) { v.step(H); if (cb) cb(v, (i + 1) * H); } };
const sumFz = v => v.wheels.reduce((a, w) => a + w.fz, 0);

console.log('\n1. Statik holat: yuk = og\'irlik, balandlik = dizayn balandligi');
NAMES.forEach(n => { const v = mk(n); run(v, 3); const e = sumFz(v) / (v.d.mass * g) - 1, dy = v.body.p[1] - v.d.comHeight, dist = (v.wheels[0].fz + v.wheels[1].fz) / sumFz(v);
  check(n, Math.abs(e) < 0.005 && Math.abs(dy) < 0.002 && Math.abs(dist - v.d.frontWeight) < 0.005, `yuk xatosi ${f(e * 100, 3)}%  balandlik xatosi ${f(dy * 1000, 2)} mm  old yuk ${f(dist * 100, 1)}% (${f(v.d.frontWeight * 100, 0)}%)`); });

console.log('\n2. Podveska chastotasi (so\'ndirishsiz tebranish) — ma\'lumotdagi Hz bilan');
NAMES.forEach(n => { const w = 0.5, avg = P.HANDLING[n].rideHz[0]; const v = mk(n, null, { dampBump: 0, dampRebound: 0, rideHz: [avg, avg], inertia: [1, 1, 1] }); v.reset(0, 0, 0); v.body.p[1] -= v.d.x0[0] * 0.3; let cr = [], last = v.body.p[1] - v.d.comHeight;
  run(v, 5, (q, t) => { const y = q.body.p[1] - q.d.comHeight; if (last < 0 && y >= 0) cr.push(t); last = y; }); const hz = (cr.length - 1) / (cr[cr.length - 1] - cr[0]); check(n, Math.abs(hz / avg - 1) < 0.05, `${f(hz)} Hz (kerak ${f(avg)})`); });

console.log('\n3. 1 m balandlikdan tashlash: 2 s ichida tinchlanadi');
NAMES.forEach(n => { const v = mk(n); v.reset(0, 0, 0, 1.0); let last = 0, pk = 0, up = 0, hit = false, land = 0;
  run(v, 5, (q, t) => { const m = Math.abs(q.body.v[1]) + Math.hypot(q.body.w[0], q.body.w[2]) * 0.5; /* gorizontal siljish 2-bosqichgacha hisobga olinmaydi: shina ishqalanishi hali yo'q */ if (m > 0.02) last = t; pk = Math.max(pk, sumFz(q)); if (q.groundedCount && !hit) { hit = true; land = t; } if (hit && !q.groundedCount) up = Math.max(up, q.body.p[1] - q.d.comHeight); });
  check(n, last - land < 2 && up < 0.15, `yerga tekkach ${f(last - land)} s  cho'qqi yuk ${f(pk / (v.d.mass * g), 1)} g  qayta sakrash ${f(up * 100, 1)} sm`); });

console.log('\n4. FPS mustaqilligi: bordyur + sakrash, 30 / 60 / 144 / 37 FPS');
NAMES.forEach(n => { const end = [30, 60, 144, 37].map(fps => { const v = mk(n, P.buildTestTrack()); v.reset(40, P.TRACK.ramp.z + 0.4, 0); v.body.v[0] = 20; v.snap(); const N = Math.round(4 * fps); for (let i = 0; i < N; i++) v.update(1 / fps); return [...v.pose.p, v.pitch(), N / fps]; });
  const ref = end[1], dist = Math.hypot(ref[0] - 40, ref[2] - P.TRACK.ramp.z); const err = Math.max(...end.map(e => Math.hypot(e[0] - ref[0], e[1] - ref[1], e[2] - ref[2]))) / dist; check(n, err < 0.01, `eng katta farq ${f(err * 100, 3)}% (${f(dist, 0)} m yo'lda)`); });

console.log('\n5. Yon kuch 0.8 g (yerdagi kontaktga): qiyshayish va yuk ko\'chishi');
NAMES.forEach(n => { const v = mk(n), ay = 0.8 * g; v.extAtGround = true; let m = { r: 0 }; const ramp = t => Math.min(1, t / 0.6); for (let i = 0; i < 3 / H; i++) { v.ext[2] = -v.d.mass * ay * ramp(i * H); v.step(H); v.body.v[0] = 0; v.body.v[2] = 0; v.body.w[1] = 0; }
  const L = v.wheels[0].fz + v.wheels[2].fz, Rr = v.wheels[1].fz + v.wheels[3].fz, dF = Math.abs(L - Rr) / 2, tr = (v.d.track[0] + v.d.track[1]) / 2, off = v.body.p[2] - v.wheels.reduce((a, w) => a + w.pz, 0) / 4, want = (v.d.mass * ay * v.body.p[1] + v.d.mass * g * Math.abs(off)) / tr, roll = v.roll() / D2R, tot = sumFz(v) / (v.d.mass * g) - 1, lift = v.wheels.filter(w => !w.grounded).length;
  const exp = Math.min(want, v.d.mass * g / 2); check(n, Math.abs(dF / exp - 1) < 0.12 && Math.abs(tot) < 0.02 && Math.abs(roll) > 0.3, `qiyshayish ${f(Math.abs(roll), 1)}°  ko'chgan yuk ${f(dF, 0)} N (hisob ${f(exp, 0)})  ko'tarilgan g'ildirak: ${lift}`); });

console.log('\n6. Tormoz kuchi 0.9 g: sho\'ng\'ish');
NAMES.forEach(n => { const v = mk(n); v.extAtGround = true; for (let i = 0; i < 2 / H; i++) { v.ext[0] = -v.d.mass * 0.9 * g * Math.min(1, i * H / 0.2); v.step(H); v.body.v[0] = 0; } const fr = (v.wheels[0].fz + v.wheels[1].fz) / sumFz(v); const want = v.d.frontWeight + 0.9 * v.body.p[1] / v.d.wheelbase; check(n, Math.abs(fr - want) < 0.05 && v.pitch() < 0, `burni ${f(-v.pitch() / D2R, 1)}° pastga  old yuk ${f(v.d.frontWeight * 100, 0)}% -> ${f(fr * 100, 0)}% (hisob ${f(want * 100, 0)}%)`); });

console.log('\n7. Bordyurlar 40 km/soat: uchib ketmaydi, ag\'darilmaydi');
P.TRACK.curbs.h.forEach((h, k) => { const r = []; let ok = true; NAMES.forEach(n => { const w = flat(); w.addBox({ x: 6, y: h / 2, z: 0, hx: 2, hy: h / 2, hz: 5 }); const v = mk(n, w); v.reset(0, 0, 0); v.body.v[0] = 11.1; let up = 0, az = 0, pv = 0; run(v, 2.5, q => { up = Math.max(up, q.body.p[1] - q.d.comHeight); az = Math.max(az, Math.abs(q.body.v[1] - pv) / H / g); pv = q.body.v[1]; }); ok = ok && up < h + 0.14 && Math.abs(v.body.p[1] - v.d.comHeight) < 0.05 && Math.abs(v.roll()) < 0.05; r.push(`${n.slice(0, 5)} ${f((up) * 100, 0)}sm/${f(az, 1)}g`); }); check(f(h * 100, 0) + ' sm', ok, r.join('  ')); });

console.log('\n8. Rampadan sakrash 90 km/soat: qo\'nish');
NAMES.forEach(n => { const v = mk(n, P.buildTestTrack()); v.reset(P.TRACK.ramp.x - 10, P.TRACK.ramp.z, 0); v.body.v[0] = 25; let air = 0, top = 0, pk = 0, was = false, re = 0, landed = false; run(v, 5, q => { if (!q.groundedCount) { if (!landed) air += H; else re = Math.max(re, q.body.p[1] - q.d.comHeight); was = true; } else if (was && air > 0.3) landed = true; top = Math.max(top, q.body.p[1] - q.d.comHeight); if (landed) pk = Math.max(pk, Math.max(...q.wheels.map(w => w.fz / q.d.fzStatic[w.axle]))); });
  const settle = Math.abs(v.body.v[1]) < 0.05 && v.body.R[4] > 0.98; check(n, settle && pk <= v.d.maxLoadFactor + 1e-6 && re < 0.5, `havoda ${f(air)} s  balandlik ${f(top)} m  g'ildirak yuki ${f(pk, 1)}x  qayta sakrash ${f(re * 100, 0)} sm`); });

console.log('\n9. Tomi bilan yiqilish: yerga botmaydi, tinchlanadi');
NAMES.forEach(n => { const v = mk(n); v.reset(0, 0, 0, 0.6, 0.1, Math.PI - 0.15); run(v, 6); const o = new Float64Array(3); let sink = 0; for (let i = 0; i < v.nHull; i++) { v.body.toWorld(o, v.d.hull[i * 3], v.d.hull[i * 3 + 1], v.d.hull[i * 3 + 2]); sink = Math.max(sink, -o[1]); } check(n, sink < 0.03 && v.speed() < 0.05, `botish ${f(sink * 1000, 1)} mm  tezlik ${f(v.speed(), 3)} m/s  ustun yo'nalishi ${f(v.body.R[4])}`); });

console.log('\n10. Energiya: so\'ndirishsiz erkin aylanish (integrator aniqligi)');
{ const v = mk('sport'); v.reset(0, 0, 0, 500); v.body.w.set([1.2, 2.0, 0.7]); const e0 = v.body.energy(); let e = 0; const T = 8; run(v, T); const vy = v.body.v[1]; v.body.v.fill(0); e = v.body.energy(); check('sport', Math.abs(e / e0 - 1) < 0.02 && Math.abs(vy + g * T) < 1e-6, `aylanish energiyasi ${f((e / e0 - 1) * 100, 3)}%  erkin tushish xatosi ${f(Math.abs(vy + g * T), 9)}`); }

console.log('\n11. 10 daqiqa tasodifiy zarbalar: NaN yo\'q, yerdan o\'tib ketmaydi');
NAMES.forEach((n, k) => { let s = 12345 + k; const rnd = () => (s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff * 2 - 1; const v = mk(n, P.buildTestTrack()); let bad = 0, minY = 9, maxV = 0; const N = 600 / H; for (let i = 0; i < N; i++) { if (i % 60 === 0) { v.ext[0] = rnd() * v.d.mass * 9; v.ext[1] = rnd() * v.d.mass * 6; v.ext[2] = rnd() * v.d.mass * 9; } if (i % 700 === 0) { v.body.w[0] += rnd() * 3; v.body.w[2] += rnd() * 3; } if (i % 2400 === 0) v.reset(rnd() * 120 + 60, rnd() * 80, rnd() * 3, 0.5, rnd(), rnd() * 3); v.step(H); const y = v.body.p[1]; if (!(y === y) || !isFinite(v.speed())) { bad++; break; } minY = Math.min(minY, y); maxV = Math.max(maxV, v.speed()); } check(n, !bad && minY > -0.1, `${N} qadam  eng past markaz ${f(minY)} m  maks. ${f(maxV * 3.6, 0)} km/soat`); });

console.log('\n12. Narxi va xotira');
{ const v = mk('sport', P.buildTestTrack()); run(v, 900); const heap = () => { if (global.gc) gc(); return process.memoryUsage().heapUsed; }; const m0 = heap(), t0 = process.hrtime.bigint(), N = 2000000; for (let i = 0; i < N; i++) v.step(H); const us = Number(process.hrtime.bigint() - t0) / N / 1000, kb = (heap() - m0) / 1024; check('sport', us < 40 && kb < 50, `${f(us, 2)} µs/qadam = kadrga ${f(us * 2 / 1000, 4)} ms (60 FPS)  ${N / 1e6} mln qadamdan keyin qolgan xotira ${f(kb, 0)} KB`); }
console.log(fails ? `\n${fails} ta test yiqildi` : '\nHammasi o\'tdi'); process.exit(fails ? 1 : 0);
