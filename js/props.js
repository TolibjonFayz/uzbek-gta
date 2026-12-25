// ============ SHAHAR BUYUMLARI (Blender modellari: assets/models/city.pack.gz) ============
// Modellar: tools/blender/city.py -> tools/pack-blender.js art/city city.pack.gz s
// Har model bir marta GPU'ga yuklanadi va instancing bilan chiziladi:
//   yaqinda (R metr) — to'liq model, uzoqda — '<nom>_lod' yengil nusxasi (400 m bo'laklarda).
//   LOD'i yo'q mayda buyumlar (skameyka, urna, gul) uzoqda umuman chizilmaydi.
window.G = window.G || {};

(function () {
  var lists = {};      // nom -> [{x, z, m: Matrix4, c: Color|null}]
  var types = [];      // finalize'dan keyin
  var chunks = [];     // uzoq nusxalar bo'laklari
  var NEAR = { chinor: 60, terak: 60, tut: 60, orik: 60, archa: 60, buta: 60, chiroq: 75, svetofor: 90, skameyka: 90, urna: 70, gulzor: 110, kiosk: 110, metro: 140, bekat: 120,
    panel5: 110, panel9: 110, yangiuy: 110, ofis: 120, minora: 150, minora2: 130, hovli1: 85, hovli2: 85,
    oshxona: 90, choyxona: 90, fastfud: 90, market: 100, benzin: 110, servis: 100, maydoncha: 80, stol: 45, javon: 50, kassa: 45,
    temur: 120, hotel: 240, kuranty: 160, arka: 160, monument: 160, teatr: 180, teleminora: 320, favvora: 90,
    chorsu: 190, rasta: 60, rasta2: 60, minor: 180, hazrat: 210, kokaldosh: 140,
    humo: 170, bunyodkor: 210, olimp: 210, muzsaroy: 170, magic: 170, charxoyoq: 150, megaplanet: 170, vokzal: 160, perron: 90, aeroport: 190, aerominora: 170, samolyot: 130, istiqlol: 170, sportmaydon: 90, hovuz: 80 };
  // shu masofadan narida bo'lak chizilmaydi: tuman 680 m da hammasini yopadi, mayda narsa undan oldinroq yo'qoladi
  var FAR = { chinor: 430, terak: 450, tut: 400, orik: 400, archa: 430, chiroq: 330, svetofor: 330, kiosk: 420, bekat: 380, metro: 420, maydoncha: 330, oshxona: 520, choyxona: 520, fastfud: 520, market: 560, benzin: 520, servis: 520, hovli1: 520, hovli2: 540, minora: 1200, minora2: 1000,
    temur: 420, hotel: 1200, kuranty: 900, teleminora: 5000, favvora: 330,
    chorsu: 1200, rasta: 260, rasta2: 260, minor: 1200, hazrat: 1200, kokaldosh: 800,
    humo: 1200, bunyodkor: 1200, olimp: 1200, muzsaroy: 1200, magic: 1200, megaplanet: 1200, vokzal: 1000, perron: 420, aeroport: 1200, aerominora: 1000, samolyot: 640, istiqlol: 1400, sportmaydon: 400, hovuz: 400 };
  var TREES = { chinor: 1, terak: 1, tut: 1, orik: 1, archa: 1, buta: 1, gulzor: 1 };

  // tunda projektor bilan yoritiladigan inshootlar
  var FLOOD = { temur: 1, kuranty: 1, arka: 1, monument: 1, teatr: 1, teleminora: 1, favvora: 1, chorsu: 1, minor: 1, hazrat: 1, kokaldosh: 1,
    humo: 1, bunyodkor: 1, olimp: 1, muzsaroy: 1, magic: 1, vokzal: 1, aeroport: 1, istiqlol: 1 };

  G.hasProp = function (name) { return !!G.rawModel('s/' + name); };

  // buyum qo'yish; model bo'lmasa false (chaqiruvchi eski shaklini chizadi)
  // o: { s: masshtab (sx, sy, sz — o'q bo'yicha alohida), y: balandlik, color: 'paint' qismining rangi, tint: butun modelga tus }
  G.prop = function (name, x, z, rot, o) {
    if (!G.hasProp(name)) return false;
    o = o || {};
    var s = o.s || 1, sy = o.sy || s;
    var m = new THREE.Matrix4().compose(new THREE.Vector3(x, o.y || 0, z),
      new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), rot || 0), new THREE.Vector3(o.sx || s, sy, o.sz || s));
    (lists[name] || (lists[name] = [])).push({
      x: x, z: z, m: m,
      paint: o.color !== undefined ? new THREE.Color(o.color) : null,
      tint: o.tint !== undefined ? new THREE.Color(o.tint) : null
    });
    return true;
  };

  var mats = {};
  // colored: instanceColor bor — r128'da bitta material ikkala holatda ishlatilsa shader adashadi
  function matOf(key, name, colored) {
    var tree = key === 'vc' && TREES[name];
    var k = tree ? 'tree' : key === 'vc' && FLOOD[name] ? 'flood' : key, id = k + (colored ? '+c' : '');
    if (mats[id]) return mats[id];
    var m;
    if (k === 'glass') m = new THREE.MeshPhongMaterial({ color: 0x9fc4d8, transparent: true, opacity: 0.32, shininess: 110, specular: 0x99aabb, side: THREE.DoubleSide, depthWrite: false });
    else if (k === 'lamp') m = G.streetLampMat || (G.streetLampMat = new THREE.MeshBasicMaterial({ color: 0x6b6552 }));
    else if (k === 'win') m = new THREE.MeshPhongMaterial({ vertexColors: true, shininess: 90, specular: 0x5f7488 });
    // tunda yonadigan derazalar (daynight.js emissive'ni boshqaradi)
    else if (k === 'winlit') m = G.winLitMat || (G.winLitMat = new THREE.MeshPhongMaterial({ vertexColors: true, shininess: 90, specular: 0x5f7488, emissive: 0x000000 }));
    // do'kon ichi: tunda chiroqdan iliq yorishadi
    else if (k === 'ichki') m = G.interiorMat || (G.interiorMat = new THREE.MeshLambertMaterial({ vertexColors: true, emissive: 0x000000 }));
    else if (k === 'flood') {
      // emissive vertex rangiga ko'paytiriladi: tunda inshoot o'z rangida yorishadi (daynight.js boshqaradi)
      m = G.floodMat || (G.floodMat = new THREE.MeshLambertMaterial({ vertexColors: true, emissive: 0x000000 }));
      m.onBeforeCompile = function (sh) {
        sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance *= vColor;');
      };
      m.customProgramCacheKey = function () { return 'flood'; };
    }
    else m = new THREE.MeshLambertMaterial({ vertexColors: true, side: tree ? THREE.DoubleSide : THREE.FrontSide });
    mats[id] = m;
    return m;
  }

  // modelni material kaliti bo'yicha alohida geometriyalarga bo'lish (atributlar umumiy)
  // far: uzoq nusxada oddiy deraza 'vc' bilan birlashadi (chizish chaqiruvi kam)
  function split(raw, far) {
    var p = raw[0], src = p.geo, vi = p.keys.indexOf('vc'), wi = p.keys.indexOf('win');
    if (!src.boundingSphere) src.computeBoundingSphere();
    var merge = far && vi >= 0 && wi >= 0;
    return p.keys.filter(function (k) { return !(merge && k === 'win'); }).map(function (key) {
      var g = new THREE.BufferGeometry(), gr = src.groups[p.keys.indexOf(key)];
      Object.keys(src.attributes).forEach(function (a) { g.setAttribute(a, src.attributes[a]); });
      var idx = src.index.array.slice(gr.start, gr.start + gr.count);
      if (merge && key === 'vc') {
        var gw = src.groups[wi], all = new Uint16Array(gr.count + gw.count);
        all.set(idx); all.set(src.index.array.subarray(gw.start, gw.start + gw.count), gr.count);
        idx = all;
      }
      g.setIndex(new THREE.BufferAttribute(idx, 1));
      g.boundingSphere = src.boundingSphere.clone();
      return { key: key, geo: g };
    });
  }

  // harakatlanadigan buyum (poyezd, charxpalak): oddiy mesh guruhi; model bo'lmasa null
  var dynMats = {};
  // sinadigan buyumlar (js/phys/game.js): ro'yxat va yashirish/qaytarish
  G.propItems = function (names) { var out = []; types.forEach(function (t) { if (names.indexOf(t.name) >= 0) t.sets.forEach(function (st) { st.items.forEach(function (it) { it.name = t.name; it.m0 = it.m0 || it.m.clone(); out.push(it); }); }); }); return out; };
  G.hideProp = function (it, hide) {
    it.m.copy(hide ? zero : it.m0);
    if (it.far) it.far.forEach(function (f) { f.mesh.setMatrixAt(f.i, hide || it.near ? zero : it.m0); f.mesh.instanceMatrix.needsUpdate = true; });
    ldx = 9;   // keyingi kadrda yaqin nusxalar qayta yig'iladi
  };
  G.propMesh = function (name) {
    var raw = G.rawModel('s/' + name);
    if (!raw) return null;
    var g = new THREE.Group();
    split(raw).forEach(function (p) {
      var k = p.key === 'vc' ? 'vc' : p.key;
      // instancing bilan umumiy material har kadrda shader almashtirmasin — nusxasi; tunda yonadiganlari umumiy qoladi
      var m = k === 'winlit' || k === 'lamp' ? matOf(k, name) : dynMats[k] || (dynMats[k] = matOf(k, '').clone());
      var mesh = new THREE.Mesh(p.geo, m);
      mesh.castShadow = !G.IS_TOUCH && k !== 'lamp';
      g.add(mesh);
    });
    return g;
  };

  G.finalizeProps = function (scene) {
    Object.keys(lists).forEach(function (name) {
      var items = lists[name], R = NEAR[name] || 100;
      items.forEach(function (it) { it.far = []; it.near = false; });
      function colorOf(it, key) { return key === 'paint' ? it.paint : key === 'vc' ? it.tint : null; }
      function hasColor(key) { return items.some(function (it) { return colorOf(it, key); }); }
      // uzoq: yengil nusxa
      var lod = G.rawModel('s/' + name + '_lod');
      if (lod) split(lod, true).forEach(function (part) {
        var arr = items.map(function (it) { return { m: it.m, c: colorOf(it, part.key) || (hasColor(part.key) ? white : null), src: it }; });
        G.addInstancedChunks(scene, part.geo, matOf(part.key, name, hasColor(part.key)), arr, 200).forEach(function (im) {
          chunks.push({ mesh: im, s: im.geometry.boundingSphere, far: FAR[name] || 660 });
        });
        arr.forEach(function (a) { a.src.far.push({ mesh: a.mesh, i: a.i }); });
      });
      // yaqin: to'liq model, sig'im — bir vaqtda R ichida bo'lishi mumkin bo'lgan eng ko'p nusxa
      var cap = 0;
      if (items.length < 1500) items.forEach(function (a) {
        var n = 0;
        for (var j = 0; j < items.length; j++) { var dx = items[j].x - a.x, dz = items[j].z - a.z; if (dx * dx + dz * dz < 4 * R * R) n++; }
        cap = Math.max(cap, n);
      });
      else {   // ko'p nusxa: 3x3 katak yig'indisi — R radiusli doirani har doim qoplaydi (yuqori chegara)
        var cn = {}; items.forEach(function (a) { var k = Math.floor(a.x / R) + ',' + Math.floor(a.z / R); cn[k] = (cn[k] || 0) + 1; });
        Object.keys(cn).forEach(function (k) { var p = k.split(','), n = 0; for (var u = -2; u <= 2; u++) for (var v = -2; v <= 2; v++) n += cn[(+p[0] + u) + ',' + (+p[1] + v)] || 0; cap = Math.max(cap, n); });
      }
      var pools = split(G.rawModel('s/' + name)).map(function (part) {
        var im = new THREE.InstancedMesh(part.geo, matOf(part.key, name, hasColor(part.key)), cap);
        im.frustumCulled = false; // sig'im o'zgaruvchan — yo'nalishni o'zimiz tekshiramiz
        im.castShadow = !G.IS_TOUCH && part.key !== 'glass' && part.key !== 'lamp';
        if (hasColor(part.key)) im.setColorAt(0, new THREE.Color(1, 1, 1)); // count = 0 dan OLDIN: massiv hajmi count'dan olinadi
        im.count = 0; im.visible = false;
        scene.add(im);
        return { key: part.key, mesh: im };
      });
      types.push({ name: name, sets: [{ items: items }], R: R, pools: pools, near: [], colorOf: colorOf, rad: G.rawModel('s/' + name)[0].geo.boundingSphere.radius });
    });
    lists = {};
  };

  // ---------- haqiqiy xarita: buyumlar bo'lak bilan birga keladi va ketadi ----------
  // data: nom -> [[x, z, y, burilish, masshtab], ...]. Qaytadi: { items, remove() }. Uzoq nusxa meshlari qayta ishlatiladi (GPU xotirasi o'smaydi)
  var tt = {}, idle = {};
  function tileType(scene, name) {
    if (tt[name]) return tt[name];
    var lod = G.rawModel('s/' + name + '_lod'), raw = G.rawModel('s/' + name);
    var t = tt[name] = { name: name, sets: [], R: NEAR[name] || 100, near: [], colorOf: function () { return null; }, rad: 0, far: lod ? split(lod, true) : [], pools: [] };
    var mk = function (geo, mat, key, n) { var im = new THREE.InstancedMesh(geo, mat, n); im.frustumCulled = false; im.castShadow = !G.IS_TOUCH && key !== 'glass' && key !== 'lamp'; im.count = 0; im.visible = false; scene.add(im); return im; };
    t.pools = split(raw).map(function (part) { var mat = matOf(part.key, name, false); return { key: part.key, geo: part.geo, mat: mat, mesh: mk(part.geo, mat, part.key, 48) }; });
    t.grow = function (p, n) { scene.remove(p.mesh); p.mesh.dispose(); p.mesh = mk(p.geo, p.mat, p.key, Math.ceil(n * 1.4)); };
    t.rad = raw[0].geo.boundingSphere.radius; types.push(t); return t;
  }
  G.propTile = function (scene, data, cx, cz, half) {
    var all = [], undo = [], q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3(), sc = new THREE.Vector3();
    Object.keys(data).forEach(function (name) {
      if (!G.hasProp(name)) return;
      var t = tileType(scene, name), items = data[name].map(function (p) { var m = new THREE.Matrix4().compose(v.set(p[0], p[2], p[1]), q.setFromAxisAngle(up, p[3] || 0), sc.set(p[4] || 1, p[4] || 1, p[4] || 1)); return { x: p[0], z: p[1], m: m, m0: m.clone(), name: name, far: [], near: false, paint: null, tint: null }; });
      var st = { items: items, x: cx, z: cz, r: half * 1.4143, any: false }; t.sets.push(st); undo.push(function () { t.sets.splice(t.sets.indexOf(st), 1); });
      var cap = 8; while (cap < items.length) cap *= 2;
      var y0 = 1e9, y1 = -1e9; items.forEach(function (it) { var y = it.m.elements[13]; if (y < y0) y0 = y; if (y > y1) y1 = y; });
      t.far.forEach(function (part, pi) {
        var key = name + '|' + pi + '|' + cap, im = (idle[key] || (idle[key] = [])).pop();
        if (!im) {
          var g = new THREE.BufferGeometry(); Object.keys(part.geo.attributes).forEach(function (a) { g.setAttribute(a, part.geo.attributes[a]); }); g.setIndex(part.geo.index);
          im = new THREE.InstancedMesh(g, matOf(part.key, name, false), cap); im.matrixAutoUpdate = false; im.frustumCulled = true;   // r128 da nusxalangan mesh sukut bo'yicha kesilmaydi
        }
        var br = part.geo.boundingSphere.radius * 1.6 + part.geo.boundingSphere.center.length() * 1.6;
        im.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(cx, (y0 + y1) / 2, cz), half * 1.4143 + (y1 - y0) / 2 + br);
        items.forEach(function (it, i) { im.setMatrixAt(i, it.m); it.far.push({ mesh: im, i: i }); }); im.count = items.length; im.instanceMatrix.needsUpdate = true; im.visible = false; scene.add(im);
        var ch = { mesh: im, s: im.geometry.boundingSphere, far: FAR[name] || 660 }; chunks.push(ch);
        undo.push(function () { chunks.splice(chunks.indexOf(ch), 1); scene.remove(im); idle[key].push(im); });
      });
      items.forEach(function (it) { all.push(it); });
    });
    lx = 1e9;                                                   // keyingi kadrda yaqin/uzoq qayta hisoblanadi
    if (G.Phys && G.Phys.propSet) G.Phys.propSet(all, true);
    return { items: all, remove: function () { undo.forEach(function (f) { f(); }); all.forEach(function (it) { it.far = []; }); if (G.Phys && G.Phys.propSet) G.Phys.propSet(all, false); lx = 1e9; } };
  };

  var zero = new THREE.Matrix4().makeScale(0, 0, 0), white = new THREE.Color(1, 1, 1);
  var lx = 1e9, lz = 1e9, ldx = 0, ldz = 0, dir = new THREE.Vector3();
  G.updateProps = function (camera, force) {
    if (!types.length) return;
    var cx = camera.position.x, cz = camera.position.z;
    camera.getWorldDirection(dir);
    var dl = Math.hypot(dir.x, dir.z) || 1, dx = dir.x / dl, dz = dir.z / dl;
    var moved = force || (cx - lx) * (cx - lx) + (cz - lz) * (cz - lz) > 16;
    if (!moved && dx * ldx + dz * ldz > 0.996) return;
    ldx = dx; ldz = dz;
    if (moved) { lx = cx; lz = cz; }
    if (moved) chunks.forEach(function (k) {
      var ex = k.s.center.x - cx, ez = k.s.center.z - cz, R = k.far + k.s.radius;
      k.mesh.visible = ex * ex + ez * ez < R * R;
    });
    types.forEach(function (t) {
      if (moved) {
        var near = [], r2 = t.R * t.R;
        for (var si = 0; si < t.sets.length; si++) for (var st = t.sets[si], far = st.r && Math.hypot(st.x - cx, st.z - cz) > st.r + t.R, i = far && !st.any ? st.items.length : (st.any = false, 0); i < st.items.length; i++) {
          var it = st.items[i], ex = it.x - cx, ez = it.z - cz, on = ex * ex + ez * ez < r2;
          if (on !== it.near) {
            it.near = on;
            for (var f = 0; f < it.far.length; f++) { it.far[f].mesh.setMatrixAt(it.far[f].i, on ? zero : it.m); it.far[f].mesh.instanceMatrix.needsUpdate = true; }
          }
          if (on) { near.push(it); st.any = true; }
        }
        t.near = near;
      }
      // orqadagilar chizilmaydi (yonidagilari va 25 m ichidagilar qoladi — soya uchun)
      var vis = t.near.filter(function (it) {
        var ax = it.x - cx, az = it.z - cz, d = Math.hypot(ax, az);
        return d < 25 + t.rad || (ax * dx + az * dz) / d > 0.1;
      });
      if (t.grow) t.pools.forEach(function (p) { if (vis.length > p.mesh.instanceMatrix.count) t.grow(p, vis.length); });
      t.pools.forEach(function (p) {
        var n = Math.min(vis.length, p.mesh.instanceMatrix.count);
        for (var k = 0; k < n; k++) {
          p.mesh.setMatrixAt(k, vis[k].m);
          if (p.mesh.instanceColor) p.mesh.setColorAt(k, t.colorOf(vis[k], p.key) || white);
        }
        p.mesh.count = n; p.mesh.visible = n > 0;
        p.mesh.instanceMatrix.needsUpdate = true;
        if (p.mesh.instanceColor) p.mesh.instanceColor.needsUpdate = true;
      });
    });
  };
})();
