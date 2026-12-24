// ============ YER TEKSTURALARI: o't, asfalt, trotuar plitkasi (protsedural, faylsiz) ============
// O'rtacha yorqinligi ~1: material rangi o'zgarmaydi, ustiga donadorlik qo'shiladi.
window.G = window.G || {};

(function () {
  var R = Math.random;
  function noiseTex(size, draw) {
    var cv = document.createElement('canvas'); cv.width = cv.height = size;
    draw(cv.getContext('2d'), size);
    var t = new THREE.CanvasTexture(cv);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = G.IS_TOUCH ? 4 : 8;
    return t;
  }
  function blob(c, S, x, y, r, col) { // chetdan o'tib takrorlanadi (chok ko'rinmaydi)
    for (var i = -1; i <= 1; i++) for (var j = -1; j <= 1; j++) {
      var X = x + i * S, Y = y + j * S;
      if (X < -r || Y < -r || X > S + r || Y > S + r) continue;
      var g = c.createRadialGradient(X, Y, 0, X, Y, r);
      g.addColorStop(0, 'rgba(' + col + ')'); g.addColorStop(1, 'rgba(' + col.replace(/[^,]+$/, '0') + ')');
      c.fillStyle = g; c.fillRect(X - r, Y - r, r * 2, r * 2);
    }
  }
  var DRAW = {
    grass: [512, function (c, S) {
      c.fillStyle = '#dfe6cf'; c.fillRect(0, 0, S, S);
      for (var i = 0; i < 46; i++) blob(c, S, R() * S, R() * S, 40 + R() * 70, R() < 0.5 ? '165,180,125,0.24' : '255,250,205,0.24');
      for (i = 0; i < 9000; i++) {
        var x = R() * S, y = R() * S, l = 4 + R() * 7;
        c.strokeStyle = R() < 0.55 ? 'rgba(95,125,70,' + (0.18 + R() * 0.25) + ')' : 'rgba(255,255,215,' + (0.12 + R() * 0.25) + ')';
        c.beginPath(); c.moveTo(x, y); c.lineTo(x + (R() - 0.5) * 5, y - l); c.stroke();
      }
    }],
    asphalt: [512, function (c, S) {
      c.fillStyle = '#e6e6e6'; c.fillRect(0, 0, S, S);
      for (var i = 0; i < 26; i++) blob(c, S, R() * S, R() * S, 40 + R() * 90, R() < 0.5 ? '175,175,180,0.16' : '255,255,250,0.18');
      for (i = 0; i < 16000; i++) {
        var v = Math.round(R() < 0.5 ? 120 + R() * 60 : 225 + R() * 30);
        c.fillStyle = 'rgba(' + v + ',' + v + ',' + v + ',0.55)'; c.fillRect(R() * S, R() * S, 1 + R() * 1.6, 1 + R() * 1.6);
      }
      c.strokeStyle = 'rgba(70,70,74,0.35)'; c.lineWidth = 1.4;
      for (i = 0; i < 5; i++) {
        var x = 60 + R() * (S - 260), y = 60 + R() * (S - 200);
        c.beginPath(); c.moveTo(x, y);
        for (var k = 0; k < 6; k++) { x += (R() - 0.4) * 34; y += (R() - 0.3) * 18; c.lineTo(x, y); }
        c.stroke();
      }
    }],
    tiles: [256, function (c, S) { // g'isht terimli yo'lka plitkasi
      c.fillStyle = '#b5b2aa'; c.fillRect(0, 0, S, S);
      var w = S / 4, h = S / 8;
      for (var r = 0; r < 8; r++) for (var q = -1; q < 5; q++) {
        var v = 222 + ((r * 7 + ((q + 4) % 4) * 5) % 6) * 6;
        c.fillStyle = 'rgb(' + v + ',' + (v - 3) + ',' + (v - 10) + ')';
        c.fillRect(q * w + (r % 2 ? w / 2 : 0) + 1.5, r * h + 1.5, w - 3, h - 3);
      }
      for (var i = 0; i < 2500; i++) { c.fillStyle = R() < 0.5 ? 'rgba(90,88,80,0.14)' : 'rgba(255,255,255,0.16)'; c.fillRect(R() * S, R() * S, 1.5, 1.5); }
    }]
  };
  var tex = {}, mats = {};
  // Tekstura dunyo koordinatasi (xz) bo'yicha yotqiziladi: mesh o'lchamidan qat'i nazar plitka bir xil (metr)
  G.groundMat = function (color, kind, metres) {
    if (G.GFX !== 'kenney') return G.mat(color);
    var id = color + kind + metres;
    if (mats[id]) return mats[id];
    var t = tex[kind] || (tex[kind] = noiseTex(DRAW[kind][0], DRAW[kind][1]));
    var m = new THREE.MeshLambertMaterial({ color: color });
    m.onBeforeCompile = function (sh) {
      sh.uniforms.gTex = { value: t };
      sh.vertexShader = 'varying vec2 vG;\n' + sh.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\n vG = (modelMatrix * vec4(position, 1.0)).xz / ' + metres.toFixed(2) + ';');
      // ikkinchi, yirik masshtab — uzoqda takrorlanish bilinmasin
      sh.fragmentShader = 'uniform sampler2D gTex;\nvarying vec2 vG;\n' + sh.fragmentShader.replace('#include <color_fragment>',
        '#include <color_fragment>\n vec3 g1 = texture2D(gTex, vG).rgb;\n' + (kind === 'tiles'
          ? ' diffuseColor.rgb *= g1 * 1.12;'
          : ' vec3 g2 = texture2D(gTex, vG * 0.137 + 0.31).rgb; ' + (kind === 'asphalt' ? 'g2 = mix(vec3(0.88), g2, 0.35); ' : '') + 'diffuseColor.rgb *= g1 * g2 * 1.32;'));
    };
    m.customProgramCacheKey = function () { return 'ground-' + kind + metres; };
    mats[id] = m;
    return m;
  };
})();
