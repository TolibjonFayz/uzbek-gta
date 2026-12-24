// ============ Aero — havo qarshiligi (maksimal tezlikni shu belgilaydi) va bosuvchi kuch ============
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, o = new Float64Array(3);
  P.stepAero = function (v, dt) {
    var B = v.body, V = B.v, R = B.R, d = v.d, s = v.fr.speed; if (s < 0.5) return;
    var k = -d.dragK * s * v.draft; B.addForce(V[0] * k, V[1] * k, V[2] * k);
    for (var a = 0; a < 2; a++) if (d.downforce[a] > 0 && (v.wheels[a * 2].grounded || v.wheels[a * 2 + 1].grounded)) {
      var f = -0.6 * d.downforce[a] * s * s; B.toWorld(o, d.axleX[a], 0, 0); B.addForceAt(R[3] * f, R[4] * f, R[5] * f, o[0], o[1], o[2]);
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
