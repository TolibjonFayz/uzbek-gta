// ============ VehicleCamera — prujinali ergashish, tezlik hissi, devorga kirib ketmaydi ============
(function (root) {
  var G = root.G = root.G || {}, P = G.Phys = G.Phys || {}, hit = { hit: false, t: 0, nx: 0, ny: 0, nz: 0, surf: 0, box: -1 };
  P.CAM = { fov: 60, fovMax: 80, fovSpeed: 78, nitroFov: 7, dist: 6.8, height: 2.45, velLook: 0.70, yawRate: 4.4, distRate: 5, accel: 0.13, side: 0.055, shakeSpeed: 42, shake: 1 };
  P.VehicleCamera = function (cam) {
    var C = P.CAM, s = { yaw: 0, dist: 0, y: 0, t: 0, imp: 0, side: 0, fov: C.fov, v: null, orbit: 0, pitch: 0 };
    this.s = s; this.kick = function (a) { s.imp = Math.min(1.2, Math.max(s.imp, a)); };
    this.reset = function () { s.v = null; };
    this.update = function (v, dt) {
      var p = v.pose.p, f = v.fr, d = v.d, sp = f.speed, head = P.poseYaw(v), beta = f.vx > 3 ? f.beta * C.velLook : 0;
      if (s.v !== v) { s.v = v; s.yaw = head; s.dist = 0; s.y = p[1]; s.imp = 0; s.fov = C.fov; }
      var dy = head + beta - s.yaw; dy -= Math.round(dy / (2 * Math.PI)) * 2 * Math.PI; s.yaw += dy * (1 - Math.exp(-(C.yawRate + sp * 0.06) * dt));
      var big = Math.max(0, d.len - 4.7), tall = Math.max(0, d.height - 1.5), ax = f.ax < -11 ? -11 : f.ax > 10 ? 10 : f.ax;
      var want = C.dist + big * 1.1 + tall * 0.8 + sp * 0.022 + ax * C.accel + v.in.nitro * 0.7; s.dist = s.dist ? s.dist + (want - s.dist) * (1 - Math.exp(-C.distRate * dt)) : want;
      s.y += (p[1] - d.comHeight - s.y) * (1 - Math.exp(-9 * dt)); s.side += (f.ay * C.side - s.side) * (1 - Math.exp(-3 * dt)); s.imp *= Math.exp(-5 * dt); s.t += dt;
      var h = C.height + tall * 1.1 + big * 0.35 + sp * 0.005, yw = s.yaw + s.orbit, cx = Math.cos(yw), cz = Math.sin(yw), D = s.dist;
      // to'siq: mashinadan kameraga nur
      var ox = p[0], oy = s.y + 1.3, oz = p[2], ex = -cx * D, ey = h - 1.3, ez = -cz * D, L = Math.sqrt(ex * ex + ey * ey + ez * ez), step = L / 4;
      for (var i = 0; i < 4; i++) if (v.world.raycast(ox + ex / L * step * i, oy + ey / L * step * i, oz + ez / L * step * i, ex / L, ey / L, ez / L, step, hit) && hit.box >= 0 && v.world.boxes[hit.box].wall) { var q = Math.max(0.35, (step * i + hit.t - 0.35) / L); ex *= q; ey = ey * q + (1 - q) * 0.9; ez *= q; break; }
      var tr = (s.imp * 0.30 + Math.max(0, sp - C.shakeSpeed) * 0.0011 + v.in.nitro * 0.012) * C.shake, rx = Math.sin(s.t * 47) * tr, ry = Math.sin(s.t * 61 + 1) * tr, rz = Math.cos(s.t * 53) * tr;
      cam.position.set(ox + ex - cz * s.side + rx, oy + ey + ry, oz + ez + cx * s.side + rz);
      cam.lookAt(ox + cx * 3.0, s.y + 1.05 + tall * 0.6, oz + cz * 3.0);
      var F = C.fov + (C.fovMax - C.fov) * Math.pow(Math.min(1, sp / C.fovSpeed), 1.15) + v.in.nitro * C.nitroFov + (ax > 0 ? ax * 0.25 : ax * 0.15); s.fov += (F - s.fov) * (1 - Math.exp(-4 * dt));
      if (Math.abs(cam.fov - s.fov) > 0.03) { cam.fov = s.fov; cam.updateProjectionMatrix(); }
    };
  };
  P.poseYaw = function (v) { var q = v.pose.q; return Math.atan2(2 * (q[0] * q[2] - q[1] * q[3]), 1 - 2 * (q[1] * q[1] + q[2] * q[2])); };
})(typeof window !== 'undefined' ? window : globalThis);
