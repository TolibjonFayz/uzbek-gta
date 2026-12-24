// Yangi fizikaning avtomatik testlari (brauzersiz):  node --expose-gc tools/phys-test.js [phase]
// Har test haqiqiy raqamni o'lchaydi va talab bilan solishtiradi; birortasi yiqilsa chiqish kodi 1.
const fs = require('fs'), path = require('path'), vm = require('vm');
const DIR = path.join(__dirname, '..', 'js', 'phys');
globalThis.G = {};
['handling', 'body', 'world', 'suspension', 'input', 'steering', 'drivetrain', 'tire', 'aero', 'drift', 'assists', 'collision', 'vehicle', 'track'].forEach(f => vm.runInThisContext(fs.readFileSync(path.join(DIR, f + '.js'), 'utf8'), { filename: f + '.js' }));
const P = G.Phys, ALL = Object.keys(P.HANDLING), NAMES = process.env.PHYS_CAR ? [process.env.PHYS_CAR] : ALL, H = 1 / P.CONST.stepHz, D2R = Math.PI / 180, g = P.CONST.gravity;
// parametrsiz: har mashina alohida jarayonda parallel sinaladi, natijalar bo'limlar bo'yicha yig'iladi
if (!process.env.PHYS_CAR) {
  const { spawn } = require('child_process'), out = {}, t0 = Date.now(); let left = ALL.length, bad = 0;
  ALL.forEach(n => { const c = spawn(process.execPath, ['--expose-gc', __filename], { env: { ...process.env, PHYS_CAR: n } }); out[n] = ''; c.stdout.on('data', d => out[n] += d); c.stderr.on('data', d => out[n] += d); c.on('close', code => { if (code) bad++; if (--left) return;
    const sec = new Map(); ALL.forEach(m => out[m].split(/\n(?=\d+\. )/).forEach(b => { const l = b.split('\n').filter(x => x.trim()), h = l.shift(); if (!h) return; if (!sec.has(h)) sec.set(h, []); sec.get(h).push(...l.filter(x => !/^(Hammasi|\d+ ta test)/.test(x))); }));
    sec.forEach((l, h) => console.log('\n' + h + '\n' + l.join('\n'))); const x = [...sec.values()].flat().filter(l => /XATO|Error/.test(l)).length; console.log(`\n${bad ? x + ' ta test yiqildi' : "Hammasi o'tdi"} (${((Date.now() - t0) / 1000).toFixed(1)} s)`); process.exitCode = bad ? 1 : 0; }); });
  return;
}
let fails = 0;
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
  run(v, 5, (q, t) => { const m = q.speed() + Math.hypot(...q.body.w) * 0.5; if (m > 0.02) last = t; pk = Math.max(pk, sumFz(q)); if (q.groundedCount && !hit) { hit = true; land = t; } if (hit && !q.groundedCount) up = Math.max(up, q.body.p[1] - q.d.comHeight); });
  check(n, last - land < 2 && up < 0.15, `yerga tekkach ${f(last - land)} s  cho'qqi yuk ${f(pk / (v.d.mass * g), 1)} g  qayta sakrash ${f(up * 100, 1)} sm`); });

console.log('\n4. FPS mustaqilligi: bordyur + sakrash, 30 / 60 / 144 / 37 FPS');
NAMES.forEach(n => { const end = [30, 60, 144, 37].map(fps => { const v = mk(n, P.buildTestTrack()); v.reset(40, P.TRACK.ramp.z + 0.4, 0); P.setSpeed(v, 20); const N = Math.round(4 * fps); for (let i = 0; i < N; i++) v.update(1 / fps); return [...v.pose.p, v.pitch(), N / fps]; });
  const ref = end[1], dist = Math.hypot(ref[0] - 40, ref[2] - P.TRACK.ramp.z); const err = Math.max(...end.map(e => Math.hypot(e[0] - ref[0], e[1] - ref[1], e[2] - ref[2]))) / dist; check(n, err < 0.01, `eng katta farq ${f(err * 100, 3)}% (${f(dist, 0)} m yo'lda)`); });

console.log('\n5. Yon kuch 0.8 g (yerdagi kontaktga): qiyshayish va yuk ko\'chishi');
NAMES.forEach(n => { const v = mk(n, null, { muMax: 0 }), ay = 0.8 * g; v.extAtGround = true; let m = { r: 0 }; const ramp = t => Math.min(1, t / 0.6); for (let i = 0; i < 3 / H; i++) { v.ext[2] = -v.d.mass * ay * ramp(i * H); v.step(H); v.body.v[0] = 0; v.body.v[2] = 0; v.body.w[1] = 0; }
  const L = v.wheels[0].fz + v.wheels[2].fz, Rr = v.wheels[1].fz + v.wheels[3].fz, dF = Math.abs(L - Rr) / 2, tr = (v.d.track[0] + v.d.track[1]) / 2, off = v.body.p[2] - v.wheels.reduce((a, w) => a + w.pz, 0) / 4, want = (v.d.mass * ay * v.body.p[1] + v.d.mass * g * Math.abs(off)) / tr, roll = v.roll() / D2R, tot = sumFz(v) / (v.d.mass * g) - 1, lift = v.wheels.filter(w => !w.grounded).length;
  const exp = Math.min(want, v.d.mass * g / 2); check(n, Math.abs(dF / exp - 1) < 0.12 && Math.abs(tot) < 0.02 && Math.abs(roll) > 0.3, `qiyshayish ${f(Math.abs(roll), 1)}°  ko'chgan yuk ${f(dF, 0)} N (hisob ${f(exp, 0)})  ko'tarilgan g'ildirak: ${lift}`); });

console.log('\n6. Tormoz kuchi 0.9 g: sho\'ng\'ish');
NAMES.forEach(n => { const v = mk(n, null, { muMax: 0 }); v.extAtGround = true; for (let i = 0; i < 2 / H; i++) { v.ext[0] = -v.d.mass * 0.9 * g * Math.min(1, i * H / 0.2); v.step(H); v.body.v[0] = 0; } const fr = (v.wheels[0].fz + v.wheels[1].fz) / sumFz(v); const want = v.d.frontWeight + 0.9 * v.body.p[1] / v.d.wheelbase; check(n, Math.abs(fr - want) < 0.05 && v.pitch() < 0, `burni ${f(-v.pitch() / D2R, 1)}° pastga  old yuk ${f(v.d.frontWeight * 100, 0)}% -> ${f(fr * 100, 0)}% (hisob ${f(want * 100, 0)}%)`); });

console.log('\n7. Bordyurlar 40 km/soat: uchib ketmaydi, ag\'darilmaydi');
P.TRACK.curbs.h.forEach((h, k) => { const r = []; let ok = true; NAMES.forEach(n => { const w = flat(); w.addBox({ x: 6, y: h / 2, z: 0, hx: 2, hy: h / 2, hz: 5 }); const v = mk(n, w); v.reset(0, 0, 0); P.setSpeed(v, 11.1); let up = 0, az = 0, pv = 0; run(v, 2.5, q => { up = Math.max(up, q.body.p[1] - q.d.comHeight); az = Math.max(az, Math.abs(q.body.v[1] - pv) / H / g); pv = q.body.v[1]; }); ok = ok && up < h + 0.14 && Math.abs(v.body.p[1] - v.d.comHeight) < 0.05 && Math.abs(v.roll()) < 0.05; r.push(`${n.slice(0, 5)} ${f((up) * 100, 0)}sm/${f(az, 1)}g`); }); check(f(h * 100, 0) + ' sm', ok, r.join('  ')); });

console.log('\n8. Rampadan sakrash 90 km/soat: qo\'nish');
NAMES.forEach(n => { const v = mk(n, P.buildTestTrack()); v.reset(P.TRACK.ramp.x - 10, P.TRACK.ramp.z, 0); P.setSpeed(v, 25); let air = 0, top = 0, pk = 0, was = false, re = 0, landed = false; run(v, 5, q => { if (!q.groundedCount) { if (!landed) air += H; else re = Math.max(re, q.body.p[1] - q.d.comHeight); was = true; } else if (was && air > 0.3) landed = true; top = Math.max(top, q.body.p[1] - q.d.comHeight); if (landed) pk = Math.max(pk, Math.max(...q.wheels.map(w => w.fz / q.d.fzStatic[w.axle]))); });
  const settle = Math.abs(v.body.v[1]) < 0.05 && v.body.R[4] > 0.98; check(n, settle && pk <= v.d.maxLoadFactor + 1e-6 && re < 0.5, `havoda ${f(air)} s  balandlik ${f(top)} m  g'ildirak yuki ${f(pk, 1)}x  qayta sakrash ${f(re * 100, 0)} sm`); });

console.log('\n9. Tomi bilan yiqilish: yerga botmaydi, tinchlanadi');
NAMES.forEach(n => { const v = mk(n, null, { flipTorque: 0 }); v.reset(0, 0, 0, 0.6, 0.1, Math.PI - 0.15); run(v, 6); const o = new Float64Array(3); let sink = 0; for (let i = 0; i < v.nHull; i++) { v.body.toWorld(o, v.d.hull[i * 3], v.d.hull[i * 3 + 1], v.d.hull[i * 3 + 2]); sink = Math.max(sink, -o[1]); } check(n, sink < 0.03 && v.speed() < 0.05, `botish ${f(sink * 1000, 1)} mm  tezlik ${f(v.speed(), 3)} m/s  ustun yo'nalishi ${f(v.body.R[4])}`); });

console.log('\n10. Energiya: so\'ndirishsiz erkin aylanish (integrator aniqligi)');
if (NAMES.includes('sport')) { const v = mk('sport', null, { airControl: 0 }); v.d.dragK = 0; v.reset(0, 0, 0, 500); v.body.w.set([1.2, 2.0, 0.7]); const e0 = v.body.energy(); let e = 0; const T = 8; run(v, T); const vy = v.body.v[1]; v.body.v.fill(0); e = v.body.energy(); check('sport', Math.abs(e / e0 - 1) < 0.02 && Math.abs(vy + g * T) < 1e-6, `aylanish energiyasi ${f((e / e0 - 1) * 100, 3)}%  erkin tushish xatosi ${f(Math.abs(vy + g * T), 9)}`); }

console.log('\n11. 10 daqiqa tasodifiy zarbalar: NaN yo\'q, yerdan o\'tib ketmaydi');
NAMES.forEach((n, k) => { let s = 12345 + k; const rnd = () => (s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff * 2 - 1; const v = mk(n, P.buildTestTrack()); let bad = 0, minY = 9, maxV = 0; const N = 600 / H; for (let i = 0; i < N; i++) { if (i % 60 === 0) { v.ext[0] = rnd() * v.d.mass * 9; v.ext[1] = rnd() * v.d.mass * 6; v.ext[2] = rnd() * v.d.mass * 9; } if (i % 45 === 0) { const r = v.raw; r.steer = rnd(); r.throttle = rnd() > -0.3 ? 1 : 0; r.brake = rnd() > 0.6 ? 1 : 0; r.handbrake = rnd() > 0.7 ? 1 : 0; r.nitro = rnd() > 0.5 ? 1 : 0; } if (i % 700 === 0) { v.body.w[0] += rnd() * 3; v.body.w[2] += rnd() * 3; } if (i % 2400 === 0) v.reset(rnd() * 120 + 60, rnd() * 80, rnd() * 3, 0.5, rnd(), rnd() * 3); v.step(H); const y = v.body.p[1]; if (!(y === y) || !isFinite(v.speed())) { bad++; break; } minY = Math.min(minY, y); maxV = Math.max(maxV, v.speed()); } check(n, !bad && minY > -0.1, `${N} qadam  eng past markaz ${f(minY)} m  maks. ${f(maxV * 3.6, 0)} km/soat`); });

console.log('\n12. Narxi va xotira');
if (NAMES.includes('sport')) { const v = mk('sport', P.buildTestTrack()); run(v, 900); const heap = () => { if (global.gc) gc(); return process.memoryUsage().heapUsed; }; const m0 = heap(), t0 = process.hrtime.bigint(), N = 2000000; for (let i = 0; i < N; i++) v.step(H); const us = Number(process.hrtime.bigint() - t0) / N / 1000, kb = (heap() - m0) / 1024; check('sport', us < 40 && kb < 50, `${f(us, 2)} µs/qadam = kadrga ${f(us * 2 / 1000, 4)} ms (60 FPS)  ${N / 1e6} mln qadamdan keyin qolgan xotira ${f(kb, 0)} KB`); }

const kmh = 3.6, setV = (v, k) => P.setSpeed(v, k / kmh);
const TARGET = { compact: [8.0, 205, 38, 42], sport: [4.2, 280, 30, 34], muscle: [4.6, 265, 35, 39], supercar: [3.0, 340, 27, 31], suv: [7.0, 225, 40, 45] };
console.log('\n13. 0-100, maksimal tezlik, 100-0 (talab ±10%)');
NAMES.forEach(n => { const T = TARGET[n]; let v = mk(n), t100 = 0; v.raw.throttle = 1; run(v, 70, (q, t) => { if (!t100 && q.fr.vx >= 100 / kmh) t100 = t; }); const top = v.fr.vx * kmh; v = mk(n); setV(v, 100); v.raw.brake = 1; let bd = 0; run(v, 8, q => { if (!bd && q.fr.vx < 0.1) bd = q.body.p[0]; });
  check(n, Math.abs(t100 / T[0] - 1) <= 0.1 && Math.abs(top / T[1] - 1) <= 0.1 && bd >= T[2] * 0.9 && bd <= T[3] * 1.1, `0-100 ${f(t100)} s (${T[0]})  maks. ${f(top, 0)} (${T[1]}) km/soat  100-0 ${f(bd, 1)} m (${T[2]}-${T[3]})`); });

console.log('\n14. 15° qiyalikda qo\'l tormozi bilan 30 s: 1 sm dan kam siljish');
NAMES.forEach(n => { const w = flat(), a = 15 * D2R; w.addBox({ x: 0, y: 12, z: 0, hx: 40, hy: 0.5, hz: 20, pitch: a }); const v = mk(n, w), r = 0.5 + v.d.comHeight; v.body.setPose(-Math.sin(a) * r, 12 + Math.cos(a) * r, 0, 0, a, 0); v.snap(); v.raw.handbrake = 1; run(v, 1.5); const p = [...v.body.p]; run(v, 30); const m = Math.hypot(...p.map((x, i) => v.body.p[i] - x)); check(n, m < 0.01, `${f(m * 1000, 2)} mm`); });

console.log('\n15. 50 m doira: eng katta yon tezlanish = ilashish (±10%)');
NAMES.forEach(n => { let best = 0; for (let k = 50; k <= 120; k += 4) { const v = mk(n); setV(v, k); let ay = 0, c = 0, R = 0, it = 0; run(v, 7, (q, t) => { const vt = k / kmh; q.raw.throttle = Math.max(0, Math.min(1, (vt - q.fr.vx) * 0.6 + 0.15)); const want = q.fr.speed / 50; q.raw.steer = Math.max(-1, Math.min(1, (want - q.fr.yaw) * 4 + (it = Math.max(-1, Math.min(1, it + (want - q.fr.yaw) * 6 * H))))); q.raw.analog = true; if (t > 4) { ay += q.fr.speed * Math.abs(q.fr.yaw); R += q.fr.speed / Math.max(0.01, q.fr.yaw); c++; } }); if (Math.abs(R / c - 50) < 4) best = Math.max(best, ay / c / g); }
  const d = P.deriveHandling(P.HANDLING[n]), v2 = best * g * 50, exp = d.muMax * Math.min(d.gripFront, d.gripRear) * (1 + 0.6 * (d.downforce[0] + d.downforce[1]) * v2 / (d.mass * g)); check(n, Math.abs(best / exp - 1) < 0.1, `${f(best)} g (shina ${f(exp)} g)`); });

console.log('\n16. Maksimal tezlikda turtki, keyin 10 s kiritishsiz: burilib ketmaydi, tebranmaydi');
NAMES.forEach(n => { const v = mk(n); setV(v, TARGET[n][1] * 0.97); v.raw.throttle = 1; run(v, 3); const z = v.body.p[2]; let yw = 0; run(v, 10, q => { yw = Math.max(yw, Math.abs(q.fr.yaw)); }); const dz = Math.abs(v.body.p[2] - z); const u = mk(n); setV(u, TARGET[n][1] * 0.97); u.raw.throttle = 1; u.raw.steer = 0.3; run(u, 0.15); u.raw.steer = 0; run(u, 1.6); let late = 0; run(u, 3, q => { late = Math.max(late, Math.abs(q.fr.yaw)); }); check(n, dz < 1 && late < 0.01, `yon siljish ${f(dz * 1000, 1)} mm  rul turtkisidan 1,6 s keyin burilish ${f(late / D2R, 3)}°/s`); });

console.log('\n17. Bir xil kiritish 30/60/144 FPS: oxirgi nuqta farqi < 1%');
NAMES.forEach(n => { const e = [30, 60, 144].map(fps => { const v = mk(n); let t = 0; for (let i = 0; i < 9 * fps; i++) { v.raw.throttle = 1; v.raw.steer = t >= 3 && t < 5 ? 0.6 : t >= 6 ? -0.4 : 0; v.update(1 / fps); t = (i + 1) / fps; } return [...v.pose.p]; }); const L = Math.hypot(e[1][0], e[1][2]), m = Math.max(...e.map(p => Math.hypot(p[0] - e[1][0], p[2] - e[1][2]))) / L; check(n, m < 0.01, `${f(m * 100, 3)}% (${f(L, 0)} m)`); });

console.log('\n18. Drift: har usul bilan kirish va 5 s faqat rul+gaz bilan ushlash');
NAMES.forEach(n => { const out = []; let ok = true; ['handbrake', 'brake', 'throttle', 'flick'].forEach(h => { const v = mk(n); setV(v, 100); let st0 = 0, hold = 0, lo = 99, hi = 0, v0 = 0, v1 = 0, how = ''; run(v, 8, (q, t) => { const r = q.raw, s = q.drift; if (s.state !== 2 && !st0) { r.steer = t < 0.3 ? (h === 'flick' ? -1 : 0) : h === 'flick' && t < 0.55 ? -1 : 1; r.throttle = h === 'throttle' ? (t > 0.6 && t < 0.85 ? 0 : 1) : 0.5; r.handbrake = h === 'handbrake' && t > 0.45 && t < 0.8 ? 1 : 0; r.brake = h === 'brake' && t > 0.6 && t < 0.85 ? 1 : 0; return; } if (!st0) { st0 = t; v0 = q.fr.speed; how = s.how; } if (t - st0 > 5) return; r.brake = r.handbrake = 0; r.steer = 0.35; r.throttle = 0.55; if (s.state === 2) hold += H; v1 = q.fr.speed; if (t > st0 + 1) { const a = -q.fr.beta * s.dir / D2R; lo = Math.min(lo, a); hi = Math.max(hi, a); } });
  const loss = (1 - Math.pow(v1 / v0, 1 / 5)) * 100; ok = ok && hold > 4.9 && how === h && lo > 15 && hi < 50 && loss > 2 && loss < 12; out.push(`${h} ${f(hold, 1)}s ${f(lo, 0)}-${f(hi, 0)}° -${f(loss, 1)}%/s`); }); check(n, ok, out.join(' | ')); });

console.log('\n19. 200 km/soatdan to\'g\'ri qattiq tormoz va burilishda oddiy tormoz: drift boshlanmaydi');
NAMES.forEach(n => { let b = 0, dr = 0; ['casual', 'balanced', 'pro'].forEach(m => { const v = mk(n, null, P.ASSISTS[m]); setV(v, Math.min(200, TARGET[n][1] * 0.97)); v.raw.brake = 1; v.body.w[1] = 0.02; run(v, 7, q => { if (q.fr.vx > 3) b = Math.max(b, Math.abs(q.fr.beta)); if (q.drift.k > 0) dr = 1; }); }); const v = mk(n); setV(v, 100); let b2 = 0; run(v, 3, (q, t) => { q.raw.steer = 0.4; q.raw.brake = t > 0.6 ? 0.5 : 0; if (q.fr.vx > 5) b2 = Math.max(b2, Math.abs(q.fr.beta)); if (q.drift.k > 0) dr = 1; }); check(n, b / D2R < 3 && !dr && b2 / D2R < 12, `to'g'ri: eng katta og'ish ${f(b / D2R, 2)}°  burilishda ${f(b2 / D2R, 1)}°`); });

console.log('\n20. Drift ulanishi, spin bo\'lishi mumkinligi, chiqishi');
NAMES.forEach(n => { const go = (over, fn) => { const v = mk(n, null, over); setV(v, 100); let mx = 0; run(v, 7, (q, t) => { fn(q.raw, t, q); mx = Math.max(mx, Math.abs(q.fr.beta)); }); return [v, mx / D2R]; }; const base = (r, t) => { r.steer = t < 0.3 ? 0 : 1; r.throttle = 0.55; r.handbrake = t > 0.45 && t < 0.85 ? 1 : 0; };
  let l1 = 0, l2 = 0; go(null, (r, t, q) => { base(r, t); if (t > 2) r.steer = -0.8; if (t > 1.2 && t < 2) l1 = Math.max(l1, -q.fr.beta / D2R); if (t > 3.5) l2 = Math.max(l2, q.fr.beta / D2R); }); const ex = go(null, (r, t) => { base(r, t); if (t > 2) { r.throttle = 0; r.steer = 0; } })[0]; const sp = go(P.ASSISTS.pro, (r, t) => { base(r, t); if (t > 0.9) r.throttle = 1; })[1]; const pr = NAMES.indexOf(n) === 0 ? 0 : 25; check(n, l1 > 15 && l2 > 15 && ex.drift.state === 0 && Math.abs(ex.fr.beta) < 0.05 && sp > pr, `ulanish ${f(l1, 0)}° -> -${f(l2, 0)}°  gaz qo'yilsa ${P.DRIFT_NAMES[ex.drift.state]}  yordamsiz xato: ${f(sp, 0)}°`); });

console.log('\n21. Devorga 20° burchakda 200 km/soat: tezlikning >= 85% i qoladi, aylanib ketmaydi');
NAMES.forEach(n => { const w = flat(), a = 20 * D2R; w.addWall(120, 40, 200, 0.5, 1.4, a); const v = mk(n, w); setV(v, Math.min(200, TARGET[n][1] * 0.95)); const v0 = v.fr.speed || v.speed(); v.raw.throttle = 0.6; let b = 0, hit = 0, va = 0, yw = 0; run(v, 4, (q, t) => { if (q.hit.seq && !hit) hit = t; if (hit && t > hit) { b = Math.max(b, Math.abs(q.fr.beta)); if (!va && t > hit + 0.5) va = q.fr.speed; } if (!hit) va = 0; else yw = Math.max(yw, Math.abs(q.fr.yaw)); }); check(n, hit && va / v0 >= 0.85 && b < 35 * D2R, `qoldi ${f(va / v0 * 100, 1)}%  eng katta og'ish ${f(b / D2R, 0)}°  burilish ${f(yw / D2R, 0)}°/s  urilish ${f(v.hit.vn, 0)} m/s`); });

console.log('\n22. To\'g\'ri devorga va yupqa ustunga 350 km/soat: o\'tib ketmaydi');
NAMES.forEach(n => { const r = [[40, 0, 0.1, 6, 'devor 20 sm'], [40, 0, 0.12, 0.12, 'ustun 24 sm']].map(q => { const w = flat(); w.addWall(q[0], q[1], q[2], q[3], 4); const v = mk(n, w); P.setSpeed(v, 97.2); let mx = -99, side = 0; run(v, 2, u => { if (Math.abs(u.body.p[2]) < 1) mx = Math.max(mx, u.body.p[0]); }); return [mx < 40, q[4], v.speed() * 3.6]; }); check(n, r.every(q => q[0]), r.map(q => `${q[1]}: to'xtadi, qaytish ${f(q[2], 0)} km/soat`).join('  ')); });

console.log('\n23. Trotuar (24 sm, qiya chet) 50 km/soat: hamma mashina chiqadi');
NAMES.forEach(n => { const w = flat(); w.addSlab(8, 40, -20, 20, 0.24, 1.0); const v = mk(n, w); setV(v, 50); let up = 0, az = 0, pv = 0; run(v, 1.7, q => { up = Math.max(up, q.body.p[1] - q.d.comHeight); az = Math.max(az, Math.abs(q.body.v[1] - pv) / H / g); pv = q.body.v[1]; }); check(n, Math.abs(v.body.p[1] - v.d.comHeight - 0.24) < 0.05 && v.fr.vx > 11 && Math.abs(v.roll()) < 0.05 && az < 9 && up < 0.64, `ustida ${f((v.body.p[1] - v.d.comHeight) * 100, 0)} sm  eng yuqori ${f(up * 100, 0)} sm  ${f(az, 1)} g  tezlik 50 -> ${f(v.fr.vx * 3.6, 0)}`); });

console.log('\n24. Ag\'darilish: keskin slalomda SUV ag\'darilishi mumkin, past mashina yo\'q; tomdan turib oladi');
NAMES.forEach(n => { const v = mk(n, null, Object.assign({}, P.ASSISTS.pro, { muMax: P.HANDLING[n].muMax * (n === 'suv' ? 1.35 : 1) })); setV(v, 110); let mr = 0; run(v, 6, (q, t) => { q.raw.steer = Math.floor(t / 0.9) % 2 ? 1 : -1; mr = Math.max(mr, Math.abs(q.roll())); }); const u = mk(n); u.reset(0, 0, 0, 0.5, 0, Math.PI - 0.1); let up = 0; run(u, 12, (q, t) => { if (!up && q.fr.up > 0.9) up = t; }); check(n, up > 0 && (n === 'suv' || mr < 0.5), `slalomda eng katta qiyshayish ${f(mr / D2R, 0)}°  tomdan turdi: ${f(up, 1)} s`); });

//NEXT
console.log(fails ? `\n${fails} ta test yiqildi` : '\nHammasi o\'tdi'); process.exit(fails ? 1 : 0);
