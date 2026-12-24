// Mashina fizikasini brauzersiz o'lchash:  node tools/test-physics.js [js/carphysics.js]
// 0-100, 100-0, burilish radiusi, rul javobi, drift — haqiqiy/NFS qiymatlari bilan solishtirish uchun.
const fs = require('fs'), path = require('path'), vm = require('vm');
const file = process.argv[2] || path.join(__dirname, '..', 'js', 'carphysics.js');
const src = fs.readFileSync(path.join(__dirname, '..', 'js', 'vehicles.js'), 'utf8');
const G = { clamp: (v, a, b) => Math.max(a, Math.min(b, v)), lerp: (a, b, t) => a + (b - a) * t };
const ctx = { window: { G }, G, Math, console }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(file, 'utf8'), ctx);
// xarakteristikalarni vehicles.js dan o'qish
const specs = {};
const re = /'([^'\n]+)':\s*\{([^{}]*?wheelR[^{}]*?)\}/g; let m;
while ((m = re.exec(src))) { const o = {}; m[2].replace(/(\w+):\s*(-?[\d.]+|'[^']*'|true)/g, (_, k, v) => { o[k] = isNaN(+v) ? (v === 'true' ? true : v.replace(/'/g, '')) : +v; }); specs[m[1]] = o; }
const DT = 1 / 60;
function mk(n, v) { return { name: n, spec: specs[n], x: 0, z: 0, heading: 0, speed: v || 0, lat: 0, fuel: 100 }; }
function run(c, inp, t, cb) { for (let i = 0; i < t / DT; i++) { G.carPhysics(c, Object.assign({ fwd: 0, steer: 0, hb: false, noFuel: false }, typeof inp === 'function' ? inp(i * DT, c) : inp), DT); if (cb && cb(c, (i + 1) * DT)) return (i + 1) * DT; } return NaN; }
const V = c => Math.hypot(c.speed, c.lat), deg = r => r * 57.2958, f = (v, n) => (isNaN(v) ? '  -  ' : v.toFixed(n === undefined ? 1 : n)).padStart(6);
const names = (process.argv[3] || 'Matiz,Damas,Cobalt,Malibu 2,Kia K5,BMW M5,Mercedes G63,Audi RS7,Lamborghini,Fura').split(',').map(n => specs[n] ? n : Object.keys(specs).find(k => k.toLowerCase().includes(n.toLowerCase()))).filter(Boolean);
console.log('mashina'.padEnd(18), '0-100 maks  100-0m | R@30 R@60 R@120 javob60 javob150 | drift: maksβ o\'rtβ tezlik% chiqish');
names.forEach(n => {
  let c = mk(n); const t100 = run(c, { fwd: 1 }, 40, k => k.speed >= 27.78);
  c = mk(n); run(c, { fwd: 1 }, 70); const vmax = c.speed * 3.6;
  c = mk(n, 27.78); run(c, { fwd: -1 }, 12, k => k.speed <= 0.3); const stop = c.x;
  const R = kmh => { if (kmh / 3.6 > specs[n].maxSpeed) return NaN; const k = mk(n, kmh / 3.6); run(k, (t, q) => ({ steer: 1, fwd: q.speed < kmh / 3.6 ? 0.6 : 0 }), 3); let a0 = Math.atan2(Math.sin(k.heading) * k.speed + Math.cos(k.heading) * k.lat, Math.cos(k.heading) * k.speed - Math.sin(k.heading) * k.lat), s = 0, tot = 0; run(k, (t, q) => ({ steer: 1, fwd: q.speed < kmh / 3.6 ? 0.6 : 0 }), 1, q => { const a = Math.atan2(Math.sin(q.heading) * q.speed + Math.cos(q.heading) * q.lat, Math.cos(q.heading) * q.speed - Math.sin(q.heading) * q.lat); let d = a - a0; while (d < -Math.PI) d += 2 * Math.PI; while (d > Math.PI) d -= 2 * Math.PI; tot += d; a0 = a; s += V(q) * DT; }); return s / Math.abs(tot); };
  const resp = kmh => { if (kmh / 3.6 > specs[n].maxSpeed) return NaN; let k = mk(n, kmh / 3.6); run(k, { steer: 1, fwd: 0.3 }, 2.5); const w = Math.abs(k.yawRate) * 0.8; k = mk(n, kmh / 3.6); return run(k, { steer: 1, fwd: 0.3 }, 2.5, q => Math.abs(q.yawRate) >= w); };
  // drift: 80 km/soat, qo'l tormozi + rul 0.5 s, keyin gaz + rul 2.5 s, keyin teskari rul
  c = mk(n, 22); let mx = 0, sum = 0, cnt = 0; run(c, t => ({ steer: 1, hb: t < 0.5, fwd: t < 0.5 ? 0 : 1 }), 3, q => { const b = Math.abs(Math.atan2(q.lat, Math.abs(q.speed))); mx = Math.max(mx, b); if (q._n = (q._n || 0) + 1, q._n > 60) { sum += b; cnt++; } });
  const vk = V(c) / 22 * 100, ex = run(c, { steer: 0, fwd: 0.4 }, 4, q => Math.abs(Math.atan2(q.lat, Math.abs(q.speed) + 0.1)) < 0.07);
  console.log(n.padEnd(18), f(t100), f(vmax, 0), f(stop, 0), '|', f(R(30)), f(R(60)), f(R(120)), f(resp(60), 2), f(resp(150), 2), '|', f(deg(mx), 0), f(deg(sum / cnt), 0), f(vk, 0), f(ex));
});
