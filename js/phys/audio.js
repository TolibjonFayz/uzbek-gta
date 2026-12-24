// ============ VehicleAudio — shina, yo'l, shamol, turbo, uzatma, podveska ovozi (hammasi telemetriyadan) ============
(function () {
  var P = G.Phys, A = null;
  function make() {
    if (!G.audioGraph) return null; var g = G.audioGraph(); if (!g || !g.ctx) return null; var c = g.ctx, n = c.sampleRate * 2, b = c.createBuffer(1, n, c.sampleRate), d = b.getChannelData(0); for (var i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    function layer(type, f, q) { var s = c.createBufferSource(); s.buffer = b; s.loop = true; var l = c.createBiquadFilter(); l.type = type; l.frequency.value = f; l.Q.value = q; var v = c.createGain(); v.gain.value = 0; s.connect(l); l.connect(v); v.connect(g.master); s.start(0, Math.random()); return { f: l.frequency, g: v.gain }; }
    function tone(type, f) { var o = c.createOscillator(); o.type = type; o.frequency.value = f; var v = c.createGain(); v.gain.value = 0; o.connect(v); v.connect(g.master); o.start(); return { f: o.frequency, g: v.gain }; }
    return { c: c, m: g.master, b: b, sq: layer('bandpass', 1500, 7), sq2: layer('bandpass', 2500, 9), road: layer('lowpass', 320, 0.5), grit: layer('bandpass', 900, 0.8), wind: layer('bandpass', 520, 0.4), turbo: tone('sine', 1500), whine: tone('triangle', 300), last: 0, gear: 1, th: 0, cd: 0, pop: 0, boost: 0 };
  }
  function burst(freq, dur, vol, type, q) { var c = A.c, t = c.currentTime, s = c.createBufferSource(); s.buffer = A.b; var f = c.createBiquadFilter(); f.type = type || 'lowpass'; f.frequency.value = freq; f.Q.value = q || 1; var g = c.createGain(); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0008, t + dur); s.connect(f); f.connect(g); g.connect(A.m); s.start(t, Math.random()); s.stop(t + dur + 0.02); }
  P.VehicleAudio = { update: function (v, dt) {
    if (!A) A = make(); if (!A) return; var c = A.c, t = c.currentTime, d = v.d, f = v.fr, D = v.dt, W = v.wheels, sq = 0, loose = 0, rough = 0, hitS = 0, i, w, set = function (p, x, k) { p.setTargetAtTime(x, t, k || 0.05); };
    for (i = 0; i < 4; i++) { w = W[i]; if (!w.grounded) continue; var S = P.SURFACES[w.surf], load = Math.min(1.6, w.fz / d.fzStatic[w.axle]), sl = P.smooth(0.8, 2.4, w.s) * load * Math.min(1, (Math.abs(w.vx) + Math.abs(w.om) * d.wheelR) / 9); if (S.rough < 0.15) sq += sl; else loose += sl; rough += S.rough * 0.25; if (w.cv > 1.6) hitS = Math.max(hitS, w.cv); }
    sq = Math.min(1, sq * 0.42); var sp = f.speed, hum = 1 + 0.12 * Math.sin(t * 31);
    set(A.sq.g, sq * 0.16); set(A.sq2.g, sq * sq * 0.09); set(A.sq.f, (1050 + sq * 420 + sp * 6) * hum, 0.03); set(A.sq2.f, (2100 + sq * 600) * hum, 0.03);
    set(A.road.g, v.groundedCount ? Math.min(0.10, sp * 0.0016) * (1 + rough * 2) : 0); set(A.road.f, 180 + sp * 9); set(A.grit.g, Math.min(0.16, rough * sp * 0.010 + loose * 0.07)); set(A.wind.g, Math.min(0.13, sp * sp * 0.000022)); set(A.wind.f, 380 + sp * 9);
    // turbo bosimi va uzatmalar vizillashi
    var spool = v.in.throttle * P.smooth(0.3, 0.75, D.rpm / d.rpm[2]); A.boost += (spool - A.boost) * (1 - Math.exp(-dt / (spool > A.boost ? 0.35 : 0.12))); var strong = P.smooth(140, 260, d.power);
    set(A.turbo.g, A.boost * 0.012 * strong); set(A.turbo.f, 1400 + A.boost * 2600); set(A.whine.g, Math.min(0.012, sp * 0.0002) * (D.gear === 0 ? 3 : 1)); set(A.whine.f, 120 + Math.abs(f.vx) * 22);
    A.cd -= dt; A.pop -= dt;
    if (D.gear !== A.gear) { if (D.gear > 0 && A.gear > 0) burst(420, 0.09, 0.16); A.gear = D.gear; }
    if (A.th > 0.7 && v.in.throttle < 0.3 && A.boost > 0.45 && strong > 0.3 && A.cd <= 0) { burst(2600, 0.28, 0.07 * strong, 'bandpass', 1.5); A.cd = 0.8; }                 // blow-off
    if (v.in.throttle < 0.2 && D.rpm > d.rpm[2] * 0.62 && strong > 0.5 && A.pop <= 0 && Math.random() < 0.25) { burst(700, 0.07, 0.14); A.pop = 0.09 + Math.random() * 0.2; v.popped = 1; }
    A.th = v.in.throttle; if (hitS && A.last <= 0) { burst(150, 0.13, Math.min(0.4, hitS * 0.07)); A.last = 0.12; } A.last -= dt;
  }, stop: function () { if (!A) return; var t = A.c.currentTime;['sq', 'sq2', 'road', 'grit', 'wind', 'turbo', 'whine'].forEach(function (k) { A[k].g.setTargetAtTime(0, t, 0.08); }); } };
})();
