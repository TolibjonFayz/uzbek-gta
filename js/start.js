// ============ KIRISH EKRANI: Blender sahnasi + spidometr-yuklagich ============
// Yuklanish = spidometr: strelka 0..100%. 100% da sahnadagi mashinalarning faralari yonadi
// (off.webp -> on.webp) va spidometr "BOSHLASH" tugmasiga aylanadi.
// Rasmlar: tools/blender/start_scene.py -> tools/start-post.py -> assets/start/
window.G = window.G || {};

(function () {
  var $ = function (id) { return document.getElementById(id); };
  var A0 = -130, A1 = 130;                 // shkala burchaklari (gradus, 0 = tepa)
  var shown = 0, target = 0, done = false, raf = 0, last = 0;

  // shkala: 10 ta katta, 40 ta kichik chiziq
  var ticks = '';
  for (var i = 0; i <= 50; i++) {
    var a = (A0 + (A1 - A0) * i / 50) * Math.PI / 180, big = i % 5 === 0, r0 = big ? 78 : 84, s = Math.sin(a), c = -Math.cos(a);
    ticks += '<path d="M' + (100 + s * r0).toFixed(1) + ' ' + (100 + c * r0).toFixed(1) + 'L' + (100 + s * 90).toFixed(1) + ' ' + (100 + c * 90).toFixed(1) +
      '" stroke="' + (i > 42 ? '#ff5a4a' : '#e9eef6') + '" stroke-width="' + (big ? 2.6 : 1.1) + '" opacity="' + (big ? 0.95 : 0.5) + '"/>';
    if (i % 10 === 0) ticks += '<text x="' + (100 + s * 65).toFixed(1) + '" y="' + (100 + c * 65 + 4).toFixed(1) + '">' + i * 2 + '</text>';
  }
  $('ldTicks').innerHTML = ticks;

  var arc = $('ldArc'), LEN = arc.getTotalLength();
  arc.style.strokeDasharray = LEN;
  function draw() {
    var k = shown / 100;
    $('ldNeedle').setAttribute('transform', 'rotate(' + (A0 + (A1 - A0) * k).toFixed(2) + ' 100 100)');
    arc.style.strokeDashoffset = (LEN * (1 - k)).toFixed(1);
    $('ldPct').textContent = Math.round(shown);
  }
  // strelka prujinadek silliq ergashadi; tab yashirin bo'lsa ham to'xtab qolmasin deb taymer ham bor
  function step(now) {
    raf = 0;
    var dt = Math.min(0.1, (now - last) / 1000 || 0.016); last = now;
    shown += (target - shown) * (1 - Math.exp(-7 * dt));
    if (target - shown < 0.3) shown = target;
    draw();
    if (shown < target) raf = requestAnimationFrame(step);
    else if (done) ignite();
  }
  function kick() { if (!raf) { last = performance.now(); raf = requestAnimationFrame(step); } }

  var lit = false;
  function ignite() {
    if (lit) return;
    lit = true;
    shown = 100; draw();
    $('startScreen').classList.add('ready');
    $('startBtn').disabled = false;
  }

  G.onLoadProgress = function (p, label) {
    target = p;
    if (label) $('ldText').textContent = label;
    $('startScreen').classList.remove('failed');
    if (p >= 100) { done = true; setTimeout(ignite, 900); }     // rAF ishlamasa ham (yashirin tab) ochiladi
    kick();
  };
  G.onLoadError = function (retry) {
    $('ldText').textContent = 'Internet uzildi';
    $('startScreen').classList.add('failed');
    $('ldRetry').onclick = function () { shown = 0; target = 0; draw(); retry(); };
  };
  draw();

  if (G.IS_TOUCH) $('ssKeys').innerHTML = '<b>Chapda</b> rul<br><b>O\'ngda</b> gaz va tormoz<br><b>💨</b> drift';

  // yengil parallaks: sichqoncha yoki telefon qiyaligi
  var scene = $('ssScene'), px = 0, py = 0;
  function par(x, y) {
    px = Math.max(-1, Math.min(1, x)); py = Math.max(-1, Math.min(1, y));
    scene.style.transform = 'scale(1.06) translate(' + (-px * 1.5).toFixed(2) + '%,' + (-py * 1.1).toFixed(2) + '%)';
  }
  $('startScreen').addEventListener('mousemove', function (e) { par(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1); });
  window.addEventListener('deviceorientation', function (e) {
    if (e.gamma === null || $('startScreen').style.display === 'none') return;
    par((innerWidth > innerHeight ? e.beta : e.gamma) / 28, 0);
  });
  // "yoqilgan" kadr oldindan yuklab qo'yiladi — yonish kechikmasin
  var on = new Image(); on.src = 'assets/start/on.webp?v=1';
})();
