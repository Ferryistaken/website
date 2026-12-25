/* Four borderless figures for the Fable-5 audit.
   Palette and type match alessandroferrari.live.
   Data: /files/fable5_viz_data.json
   Only FIG_001 is scroll-driven, locked 1:1 to viewport progress. */
(function () {
  var INK = "#202423";
  var RED = "#d01212";
  var RULE = "#e9e9e9";
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function $(id) { return document.getElementById(id); }

  function ink(a) { return "rgba(32,36,35," + a + ")"; }
  function red(a) { return "rgba(208,18,18," + a + ")"; }

  function fit(canvas) {
    var dpr = Math.max(1, window.devicePixelRatio || 1);
    var rect = canvas.getBoundingClientRect();
    var w = Math.max(1, Math.round(rect.width));
    var h = Math.max(1, Math.round(rect.height));
    var bw = Math.round(w * dpr);
    var bh = Math.round(h * dpr);
    if (canvas.width !== bw || canvas.height !== bh) {
      canvas.width = bw;
      canvas.height = bh;
    }
    var ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    return { ctx: ctx, w: w, h: h };
  }

  function hair(ctx, x1, y1, x2, y2, color, width) {
    ctx.strokeStyle = color || RULE;
    ctx.lineWidth = width || 1;
    ctx.beginPath();
    ctx.moveTo(Math.round(x1) + 0.5, Math.round(y1) + 0.5);
    ctx.lineTo(Math.round(x2) + 0.5, Math.round(y2) + 0.5);
    ctx.stroke();
  }

  function fira(ctx, text, x, y, color, align, size) {
    ctx.fillStyle = color || ink(0.55);
    ctx.font = (size || 11) + "px 'Fira Code', ui-monospace, monospace";
    ctx.textAlign = align || "left";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x, y);
  }

  function inter(ctx, text, x, y, color, align, size, weight) {
    ctx.fillStyle = color || ink(0.72);
    ctx.font = (weight || 200) + " " + (size || 13) + "px Inter, sans-serif";
    ctx.textAlign = align || "left";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x, y);
  }

  function junicode(ctx, text, x, y, color, align, size) {
    ctx.fillStyle = color || INK;
    ctx.font = (size || 22) + "px Junicode, Domine, serif";
    ctx.textAlign = align || "left";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x, y);
  }

  function mulberry32(a) {
    return function () {
      a |= 0;
      a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  function lerp(a, b, t) { return a + (b - a) * t; }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function ease(t) { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); }
  function span(p, a, b) { return ease((p - a) / (b - a)); }

  function ulpOf(w, mantBits) {
    if (!(w > 0)) return 0;
    var e = Math.floor(Math.log2(w));
    return Math.pow(2, e - mantBits);
  }

  function rawProgress(rect, vh) {
    var start = vh * 0.78;
    var end = vh * 0.10;
    return clamp((start - rect.top) / (start - end), 0, 1);
  }

  var fig1scroll = { raw: 0, p: 0, manual: false };
  var vizData = null;
  var fig2mant = 7;
  var fig3filter = "all";
  var fig2DrawnKey = "";
  var fig3DrawnKey = "";
  var fig4DrawnKey = "";

  /* ---------- FIG_001: 3D ink cloud ---------- */
  var cloud = null;
  var fig1 = {
    yaw: 0.55,
    pitch: 0.28,
    vyaw: 0,
    vpitch: 0,
    dragging: false,
    lastX: 0,
    lastY: 0,
    startX: 0,
    startY: 0,
    axis: null,
    shatter: 0,
    zoom: 0,
    mode: "intact"
  };

  function buildCloud() {
    var rnd = mulberry32(0x51f15e);
    var pts = [];
    var i, y, r, theta, rad, jx, jy, jz;
    var golden = Math.PI * (3 - Math.sqrt(5));
    for (i = 0; i < 5760; i++) {
      y = 1 - (i / 5759) * 2;
      r = Math.sqrt(Math.max(0, 1 - y * y));
      theta = golden * i;
      rad = 0.78 + rnd() * 0.22;
      jx = (rnd() - 0.5) * 0.045;
      jy = (rnd() - 0.5) * 0.045;
      jz = (rnd() - 0.5) * 0.045;
      pts.push({
        x: Math.cos(theta) * r * rad + jx,
        y: y * rad + jy,
        z: Math.sin(theta) * r * rad + jz,
        kind: "base",
        shatter: false,
        sx: 0, sy: 0, sz: 0
      });
    }
    var vanishN = Math.round(240 * 0.7153);
    for (i = 0; i < 240; i++) {
      var t = i / 239;
      var ang = t * Math.PI * 7.2 + rnd() * 0.35;
      var tube = 0.07 + rnd() * 0.09;
      var helixR = 0.16 + 0.07 * Math.sin(t * Math.PI * 3);
      var cx = Math.cos(ang) * helixR + (rnd() - 0.5) * tube;
      var cy = (t - 0.5) * 0.62 + (rnd() - 0.5) * tube;
      var cz = Math.sin(ang) * helixR + (rnd() - 0.5) * tube;
      var shatter = i < vanishN;
      var dirx = cx + (rnd() - 0.5) * 0.4;
      var diry = cy + (rnd() - 0.5) * 0.4;
      var dirz = cz + (rnd() - 0.5) * 0.4;
      var len = Math.sqrt(dirx * dirx + diry * diry + dirz * dirz) || 1;
      var dist = 0.72 + rnd() * 0.55;
      pts.push({
        x: cx, y: cy, z: cz,
        kind: "lora",
        shatter: shatter,
        sx: cx + dirx / len * dist,
        sy: cy + diry / len * dist,
        sz: cz + dirz / len * dist
      });
    }
    cloud = pts;
  }

  function rotatePoint(p, yaw, pitch) {
    var cy = Math.cos(yaw), sy = Math.sin(yaw);
    var cp = Math.cos(pitch), sp = Math.sin(pitch);
    var x1 = p.x * cy - p.z * sy;
    var z1 = p.x * sy + p.z * cy;
    var y1 = p.y * cp - z1 * sp;
    var z2 = p.y * sp + z1 * cp;
    return { x: x1, y: y1, z: z2 };
  }

  function drawFig1() {
    var canvas = $("fig1-cloud");
    if (!canvas || !cloud) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    var mobile = w < 520;
    var cx = w * 0.5;
    var cy = h * 0.50;
    var zoom = fig1.zoom;
    var scale = Math.min(w, h) * lerp(0.46, 0.78, zoom);
    var persp = lerp(2.55, 1.85, zoom);
    var shatter = fig1.shatter;
    var yaw = fig1.yaw + fig1scroll.p * 0.42;
    var projected = [];
    var i, p, q, px, py, pz, depth, alpha, rad;

    for (i = 0; i < cloud.length; i++) {
      p = cloud[i];
      var x = p.x, y = p.y, z = p.z;
      if (p.kind === "lora" && p.shatter) {
        x = lerp(p.x, p.sx, shatter);
        y = lerp(p.y, p.sy, shatter);
        z = lerp(p.z, p.sz, shatter);
      }
      q = rotatePoint({ x: x, y: y, z: z }, yaw, fig1.pitch);
      pz = q.z + persp;
      if (pz < 0.2) pz = 0.2;
      px = cx + (q.x / pz) * scale * persp;
      py = cy + (q.y / pz) * scale * persp;
      depth = clamp((q.z + 1.15) / 2.3, 0, 1);
      projected.push({
        x: px, y: py, z: q.z, depth: depth,
        kind: p.kind, shatter: p.shatter
      });
    }
    projected.sort(function (a, b) { return a.z - b.z; });

    for (i = 0; i < projected.length; i++) {
      p = projected[i];
      if (p.kind === "base") {
        alpha = lerp(0.08, 0.20, p.depth) * lerp(1, 0.10, zoom);
        rad = lerp(0.55, 1.35, p.depth) * (mobile ? 0.85 : 1);
        ctx.fillStyle = ink(alpha);
      } else if (p.shatter && shatter > 0.02) {
        alpha = lerp(0.82, lerp(0.28, 0.62, p.depth), shatter);
        rad = lerp(1.7, 1.45, shatter) * lerp(0.9, 1.35, p.depth) * (zoom ? 1.25 : 1);
        ctx.fillStyle = shatter > 0.35 ? red(clamp(alpha, 0.18, 0.78)) : ink(0.78);
      } else {
        alpha = lerp(0.55, 0.92, p.depth);
        rad = lerp(1.35, 2.15, p.depth) * (zoom ? 1.35 : 1) * (mobile ? 0.9 : 1);
        ctx.fillStyle = ink(alpha);
      }
      ctx.beginPath();
      ctx.arc(p.x, p.y, rad, 0, Math.PI * 2);
      ctx.fill();
    }

    var pct = (shatter * 71.5).toFixed(1) + "%";
    if (!mobile) {
      junicode(ctx, pct, 18, 28, shatter > 0.08 ? RED : INK, "left", 28);
      inter(ctx, shatter > 0.08 ? "of the LoRA snapped back to zero" : "of the LoRA still intact", 18, 52, ink(0.55), "left", 13, 200);
    } else {
      junicode(ctx, pct, 8, 20, shatter > 0.08 ? RED : INK, "left", 22);
    }
  }

  function syncFig1Tabs() {
    document.querySelectorAll("[data-fig1]").forEach(function (b) {
      var key = b.getAttribute("data-fig1");
      var on = key === "zoom" ? fig1.zoom > 0.5 : key === fig1.mode;
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function bindFig1() {
    var canvas = $("fig1-cloud");
    if (!canvas) return;
    canvas.style.touchAction = "pan-y";
    canvas.addEventListener("pointerdown", function (e) {
      fig1.startX = e.clientX;
      fig1.startY = e.clientY;
      fig1.lastX = e.clientX;
      fig1.lastY = e.clientY;
      fig1.axis = e.pointerType === "touch" ? null : "drag";
      fig1.dragging = e.pointerType !== "touch";
      fig1.vyaw = 0;
      fig1.vpitch = 0;
      if (fig1.dragging) canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener("pointermove", function (e) {
      var dx0 = e.clientX - fig1.startX;
      var dy0 = e.clientY - fig1.startY;
      if (fig1.axis === null) {
        if (Math.abs(dx0) < 7 && Math.abs(dy0) < 7) return;
        fig1.axis = Math.abs(dx0) > Math.abs(dy0) ? "drag" : "scroll";
        if (fig1.axis === "drag") {
          fig1.dragging = true;
          canvas.setPointerCapture(e.pointerId);
        }
      }
      if (!fig1.dragging || fig1.axis !== "drag") return;
      var dx = e.clientX - fig1.lastX;
      var dy = e.clientY - fig1.lastY;
      fig1.yaw += dx * 0.008;
      fig1.pitch = clamp(fig1.pitch + dy * 0.008, -0.95, 0.95);
      fig1.vyaw = dx * 0.008;
      fig1.vpitch = dy * 0.004;
      fig1.lastX = e.clientX;
      fig1.lastY = e.clientY;
      drawFig1();
    });
    function endDrag() {
      fig1.dragging = false;
      fig1.axis = null;
    }
    canvas.addEventListener("pointerup", endDrag);
    canvas.addEventListener("pointercancel", endDrag);

    document.querySelectorAll("[data-fig1]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var next = btn.getAttribute("data-fig1");
        if (fig1scroll.manual && btn.getAttribute("aria-pressed") === "true" && next !== "zoom") {
          fig1scroll.manual = false;
          applyFig1FromScroll();
          drawFig1();
          return;
        }
        fig1scroll.manual = true;
        if (next === "zoom") {
          fig1.zoom = fig1.zoom > 0.5 ? 0 : 1;
        } else {
          fig1.mode = next;
          fig1.shatter = next === "bf16" ? 1 : 0;
        }
        syncFig1Tabs();
        drawFig1();
      });
    });
  }

  function applyFig1FromScroll() {
    var p1 = fig1scroll.p;
    if (!fig1scroll.manual) {
      fig1.shatter = p1 <= 0.22 ? 0 : (p1 >= 0.72 ? 1 : span(p1, 0.22, 0.72));
      fig1.mode = fig1.shatter > 0.5 ? "bf16" : "intact";
      syncFig1Tabs();
    }
    var el = $("FIG_001");
    if (el) {
      el.setAttribute("data-scroll-p", fig1scroll.p.toFixed(3));
      el.setAttribute("data-scroll-manual", fig1scroll.manual ? "1" : "0");
    }
  }

  function sampleFig1() {
    var el = $("FIG_001");
    if (!el) return;
    var vh = window.innerHeight || 1;
    var rect = el.getBoundingClientRect();
    fig1scroll.raw = reduceMotion ? 1 : rawProgress(rect, vh);
    fig1scroll.p = fig1scroll.raw;
    applyFig1FromScroll();
  }

  /* ---------- FIG_002: mantissa teeth ---------- */
  function drawFig2(data) {
    var canvas = $("fig2-cloud");
    if (!canvas || !data) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    var mobile = w < 520;
    var pts = data.deadzone_points_log10;
    var mant = fig2mant;
    var left = mobile ? 36 : 52;
    var right = w - (mobile ? 16 : 24);
    var lineY = h - (mobile ? 52 : 58);
    var mountTop = mobile ? 28 : 34;
    var umin = -1.25;
    var umax = 3.35;
    function X(u) { return left + (u - umin) / (umax - umin) * (right - left); }

    var half = mant === 10 ? 0.5 / 8 : 0.5;
    var step = mant === 10 ? 0.125 : 1;
    var trapped = 0;
    var i, p, ww, dw, u, surv;

    ctx.fillStyle = red(0.07);
    ctx.fillRect(X(-half), mountTop, X(half) - X(-half), lineY - mountTop);

    var tick = Math.ceil(umin / step) * step;
    for (; tick <= umax + 1e-9; tick += step) {
      var tx = X(tick);
      var major = Math.abs(tick / (mant === 10 ? 1 : 1) - Math.round(tick)) < 1e-6;
      hair(ctx, tx, lineY - (major ? 16 : 8), tx, lineY + (major ? 10 : 5), major ? ink(0.55) : ink(0.22), major ? 1.15 : 0.8);
    }
    hair(ctx, left, lineY, right, lineY, ink(0.7), 1.15);
    hair(ctx, X(-half), mountTop, X(-half), lineY, red(0.45), 1);
    hair(ctx, X(half), mountTop, X(half), lineY, red(0.45), 1);

    var rain = [];
    for (i = 0; i < pts.length; i++) {
      p = pts[i];
      ww = Math.pow(10, p[0]);
      dw = Math.pow(10, p[1]);
      u = dw / ulpOf(ww, 7);
      surv = mant === 10 ? p[3] : p[2];
      if (!surv) trapped++;
      rain.push({ u: u, surv: surv, i: i });
    }

    var base = lineY - 12;
    var peak = mountTop + 16;
    var maxRise = Math.max(24, base - peak);
    var binW = mobile ? 2.2 : 2.6;
    var bins = {};
    rain.forEach(function (pt) {
      var land = clamp(pt.u, 0, umax - 0.02);
      var bin = Math.round(X(land) / binW);
      bins[bin] = (bins[bin] || 0) + 1;
    });
    var maxCount = 1;
    Object.keys(bins).forEach(function (k) {
      if (bins[k] > maxCount) maxCount = bins[k];
    });
    var seen = {};
    rain.forEach(function (pt) {
      var overflow = pt.u > umax - 0.02;
      var land = overflow ? umax - 0.03 : clamp(pt.u, 0, umax - 0.02);
      var px = X(land);
      var bin = Math.round(px / binW);
      seen[bin] = (seen[bin] || 0) + 1;
      var col = bins[bin] || 1;
      var rise = overflow ? 3 + (pt.i % 5) * 1.4 : (seen[bin] / col) * (col / maxCount) * maxRise;
      var py = base - rise;
      ctx.beginPath();
      ctx.fillStyle = pt.surv ? ink(0.50) : red(0.38);
      ctx.arc(px + ((pt.i % 3) - 1) * 0.4, py, overflow ? 0.9 : 1.05, 0, Math.PI * 2);
      ctx.fill();
      if (!pt.surv) {
        ctx.beginPath();
        ctx.fillStyle = red(0.62);
        ctx.arc(X(((pt.i % 13) - 6) * 0.004), lineY, 0.85, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.beginPath();
        ctx.fillStyle = ink(0.72);
        ctx.arc(X(clamp(pt.u, 0.02, umax - 0.03)), lineY, 0.95, 0, Math.PI * 2);
        ctx.fill();
      }
    });

    fira(ctx, "W−ULP", X(-1), lineY + 22, ink(0.45), "center", mobile ? 9 : 11);
    fira(ctx, "W", X(0), lineY + 22, INK, "center", mobile ? 10 : 12);
    fira(ctx, "W+ULP", X(1), lineY + 22, ink(0.45), "center", mobile ? 9 : 11);
    if (!mobile) {
      fira(ctx, "W+2·ULP", X(2), lineY + 22, ink(0.4), "center", 11);
      fira(ctx, "W+3·ULP", X(3), lineY + 22, ink(0.4), "center", 11);
    }
    inter(ctx, mant === 10 ? "½ ULP F16" : "½ ULP BF16", X(half) + 6, mountTop + 12, RED, "left", mobile ? 11 : 12, 400);
    inter(ctx, "snapped onto W", X(0) - (mobile ? 10 : 8), mountTop + (mobile ? 28 : 32), red(0.85), "right", mobile ? 11 : 13, 200);
    if (!mobile) {
      inter(ctx, "cleared the ridge", X(2.4), mountTop + 18, ink(0.62), "left", 13, 200);
    }

    var readout = $("fig2-readout");
    if (readout) {
      var pct = (100 * trapped / pts.length).toFixed(1);
      readout.textContent = (mant === 10 ? "F16" : "BF16") +
        " · " + pct + "% of the 4,000-point sample snaps onto W";
    }
  }

  /* ---------- FIG_003: 512 rotated filaments ---------- */
  function drawFig3(data) {
    var canvas = $("fig3-cloud");
    if (!canvas || !data) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    var mobile = w < 520;
    var rows = data.subspace_rows_normalized;
    var ax = mobile ? 28 : 46;
    var ay = h - (mobile ? 42 : 52);
    var maxR = Math.min(w - ax - (mobile ? 18 : 36), ay - (mobile ? 28 : 36));
    var scale = maxR / 1.08;

    ctx.strokeStyle = RULE;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(ax, ay, scale, -Math.PI / 2, 0.08);
    ctx.stroke();
    hair(ctx, ax, ay, ax + scale + 8, ay, ink(0.45), 1);
    hair(ctx, ax, ay, ax, ay - scale - 6, RULE, 1);
    fira(ctx, "1.0", ax + scale + 4, ay - 12, ink(0.4), "left", 11);
    inter(ctx, "0° ideal rank-32", ax + 10, ay + (mobile ? 16 : 18), ink(0.62), "left", mobile ? 11 : 13, 200);

    function filament(row, color, dot) {
      var x = row[0], y = row[1];
      var r = Math.hypot(x, y);
      var th = Math.atan2(y, x);
      var px = ax + Math.cos(th) * r * scale;
      var py = ay - Math.sin(th) * r * scale;
      ctx.strokeStyle = color;
      ctx.lineWidth = 0.65;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(px, py);
      ctx.stroke();
      ctx.beginPath();
      ctx.fillStyle = dot;
      ctx.arc(px, py, mobile ? 1.35 : 1.55, 0, Math.PI * 2);
      ctx.fill();
    }

    var i;
    if (fig3filter !== "f16") {
      for (i = 0; i < rows.bf16.length; i++) {
        filament(rows.bf16[i], red(0.20), red(0.78));
      }
    }
    if (fig3filter !== "bf16") {
      for (i = 0; i < rows.f16.length; i++) {
        filament(rows.f16[i], ink(0.22), ink(0.82));
      }
    }

    if (fig3filter !== "f16") {
      inter(ctx, mobile ? "BF16 · 58.5% outside" : "BF16 · 58.5% of squared norm outside the plane", ax + 8, mobile ? 18 : 22, RED, "left", mobile ? 12 : 13, 400);
    }
    if (fig3filter !== "bf16") {
      inter(ctx, mobile ? "F16 · 6.0% outside" : "F16 · 6.0% outside the plane", ax + scale * 0.42, ay + (mobile ? 16 : 18), ink(0.78), "left", mobile ? 12 : 13, 400);
    }
  }

  /* ---------- FIG_004: eroded stipple and nested noise ---------- */
  function drawFig4() {
    var canvas = $("fig4-plate");
    if (!canvas) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    var mobile = w < 560;
    var quants = [
      ["IQ2_XXS", 0.994, true],
      ["IQ2_XS", 0.998, true],
      ["Q3_K_M", 0.527, false],
      ["IQ4_XS", 0.515, false],
      ["Q4_K_M", 0.484, false],
      ["Q6_K", 1.001, true],
      ["Q8_0", 1.001, true]
    ];
    var pad = mobile ? 8 : 16;
    var top = 26;
    var blockBot = mobile ? h * 0.46 : h * 0.48;
    var slot = (w - pad * 2) / quants.length;
    var nx = mobile ? 8 : 11;
    var ny = mobile ? 22 : 28;
    var rnd = mulberry32(0x4b17c0);

    inter(ctx, mobile ? "matched projection" : "matched projection, blk.3.attn_k", pad, 12, ink(0.55), "left", 12, 200);

    quants.forEach(function (q) {
      var i = quants.indexOf(q);
      var x0 = pad + slot * i + slot * 0.16;
      var x1 = pad + slot * (i + 1) - slot * 0.16;
      var y0 = top;
      var y1 = blockBot - 28;
      var keep = clamp(q[1], 0, 1);
      var total = nx * ny;
      var solid = Math.round(total * keep);
      var cells = [];
      var c, r;
      for (r = 0; r < ny; r++) {
        for (c = 0; c < nx; c++) cells.push([c, r]);
      }
      for (c = cells.length - 1; c > 0; c--) {
        r = Math.floor(rnd() * (c + 1));
        var tmp = cells[c];
        cells[c] = cells[r];
        cells[r] = tmp;
      }
      cells.forEach(function (cell, idx) {
        var px = x0 + (cell[0] + 0.5) * (x1 - x0) / nx;
        var py = y0 + (cell[1] + 0.5) * (y1 - y0) / ny;
        ctx.beginPath();
        if (idx < solid) {
          ctx.fillStyle = q[2] ? ink(0.78) : ink(0.70);
          ctx.arc(px, py, mobile ? 1.15 : 1.35, 0, Math.PI * 2);
        } else if (idx < solid + Math.ceil((total - solid) * 0.42)) {
          ctx.fillStyle = red(0.55);
          ctx.arc(px, py, mobile ? 0.95 : 1.05, 0, Math.PI * 2);
        } else {
          return;
        }
        ctx.fill();
      });
      fira(ctx, q[1].toFixed(3), (x0 + x1) / 2, y1 + 12, q[2] ? ink(0.7) : red(0.9), "center", mobile ? 9 : 11);
      fira(ctx, q[0], (x0 + x1) / 2, blockBot - 4, ink(0.55), "center", mobile ? 8 : 11);
    });

    var divY = blockBot + 10;
    hair(ctx, pad, divY, w - pad, divY, RULE);

    var noise = 0.1719;
    var lora = 0.0604;
    var cy = mobile ? divY + (h - divY) * 0.34 : divY + (h - divY) * 0.52;
    var cx = mobile ? w * 0.50 : w * 0.30;
    var rOuter = mobile ? Math.min(w * 0.28, (h - divY) * 0.32) : Math.min(118, (h - divY) * 0.38);
    var rInner = rOuter * Math.sqrt(lora / noise);
    var nOuter = mobile ? 420 : 720;
    var nInner = mobile ? 260 : 460;
    var k, ang, rad, px, py;

    for (k = 0; k < nOuter; k++) {
      ang = rnd() * Math.PI * 2;
      rad = Math.sqrt(rnd()) * rOuter;
      px = cx + Math.cos(ang) * rad;
      py = cy + Math.sin(ang) * rad;
      ctx.beginPath();
      ctx.fillStyle = red(0.28);
      ctx.arc(px, py, 1.05, 0, Math.PI * 2);
      ctx.fill();
    }
    for (k = 0; k < nInner; k++) {
      ang = rnd() * Math.PI * 2;
      rad = Math.sqrt(rnd()) * rInner;
      px = cx + Math.cos(ang) * rad;
      py = cy + Math.sin(ang) * rad;
      ctx.beginPath();
      ctx.fillStyle = ink(0.72);
      ctx.arc(px, py, 1.15, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.strokeStyle = red(0.35);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(cx, cy, rOuter, 0, Math.PI * 2);
    ctx.stroke();
    ctx.strokeStyle = ink(0.35);
    ctx.beginPath();
    ctx.arc(cx, cy, rInner, 0, Math.PI * 2);
    ctx.stroke();

    if (mobile) {
      inter(ctx, "Q4_K_M noise · 0.1719 · 2.8×", cx, cy + rOuter + 16, RED, "center", 12, 400);
      inter(ctx, "LoRA · 0.0604 · 1×", cx, cy + rOuter + 32, ink(0.75), "center", 12, 200);
    } else {
      inter(ctx, "Q4_K_M noise · 0.1719 · 2.8×", cx + rOuter + 16, cy - 18, RED, "left", 13, 400);
      inter(ctx, "LoRA vs base Q8_0 · 0.0604 · 1×", cx + rOuter + 16, cy + 4, ink(0.75), "left", 13, 200);
    }

    var trio = [
      ["75", "Base", INK],
      ["74", "Fixed FP32", INK],
      ["60", "Shipped Unsloth", RED]
    ];
    ctx.font = "200 12px Inter, sans-serif";
    var lastLabelW = ctx.measureText("Shipped Unsloth").width;
    var colGap = mobile ? 112 : 108;
    var trioW = colGap * 2 + lastLabelW;
    var tx = mobile ? pad : Math.min(w * 0.58, w - pad - trioW);
    if (tx + trioW > w - pad) tx = Math.max(pad, w - pad - trioW);
    var ty = mobile ? h - 90 : divY + 36;
    inter(ctx, "LiveCodeBench v6, Q8_0", tx, ty, ink(0.55), "left", 12, 200);
    trio.forEach(function (row, i) {
      var x = tx + i * colGap;
      junicode(ctx, row[0], x, ty + 32, row[2], "left", mobile ? 28 : 34);
      inter(ctx, row[1], x, ty + 56, ink(0.6), "left", 12, 200);
    });
    fira(ctx, "/ 175", tx, ty + 76, ink(0.45), "left", 11);
  }

  function setPressed(selector, attr, value) {
    document.querySelectorAll(selector).forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute(attr) === value ? "true" : "false");
    });
  }

  function canvasKey(id) {
    var canvas = $(id);
    if (!canvas) return "";
    var rect = canvas.getBoundingClientRect();
    return Math.round(rect.width) + "x" + Math.round(rect.height) + "@" + (window.devicePixelRatio || 1);
  }

  function drawStatic(force) {
    if (vizData) {
      var k2 = canvasKey("fig2-cloud") + ":" + fig2mant;
      if (force || k2 !== fig2DrawnKey) {
        drawFig2(vizData);
        fig2DrawnKey = k2;
      }
      var k3 = canvasKey("fig3-cloud") + ":" + fig3filter;
      if (force || k3 !== fig3DrawnKey) {
        drawFig3(vizData);
        fig3DrawnKey = k3;
      }
    }
    var k4 = canvasKey("fig4-plate");
    if (force || k4 !== fig4DrawnKey) {
      drawFig4();
      fig4DrawnKey = k4;
    }
  }

  var fig1Raf = 0;

  function paintFig1() {
    fig1Raf = 0;
    sampleFig1();
    if (!fig1.dragging) {
      fig1.yaw += fig1.vyaw;
      fig1.pitch += fig1.vpitch;
      fig1.vyaw *= 0.86;
      fig1.vpitch *= 0.82;
      fig1.pitch = clamp(fig1.pitch, -0.85, 0.85);
    }
    drawFig1();
    if (!fig1.dragging && (Math.abs(fig1.vyaw) > 0.0004 || Math.abs(fig1.vpitch) > 0.0004)) {
      fig1Raf = requestAnimationFrame(paintFig1);
    }
  }

  function requestFig1Paint() {
    if (fig1Raf) return;
    fig1Raf = requestAnimationFrame(paintFig1);
  }

  function bind() {
    buildCloud();
    bindFig1();
    fig2mant = 7;
    fig3filter = "all";
    setPressed("[data-fig2]", "data-fig2", "bf16");
    setPressed("[data-fig3]", "data-fig3", "all");
    if (reduceMotion) {
      fig1scroll.p = 1;
      fig1scroll.raw = 1;
      fig1.shatter = 1;
      fig1.mode = "bf16";
      syncFig1Tabs();
    }

    document.querySelectorAll("[data-fig2]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        fig2mant = btn.getAttribute("data-fig2") === "f16" ? 10 : 7;
        setPressed("[data-fig2]", "data-fig2", fig2mant === 10 ? "f16" : "bf16");
        drawStatic(true);
      });
    });
    document.querySelectorAll("[data-fig3]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        fig3filter = btn.getAttribute("data-fig3");
        setPressed("[data-fig3]", "data-fig3", fig3filter);
        drawStatic(true);
      });
    });

    function start() {
      fetch("/files/fable5_viz_data.json")
        .then(function (r) { return r.json(); })
        .then(function (json) {
          vizData = json;
          drawStatic(true);
        })
        .catch(function () {
          var note = $("fig-error");
          if (note) note.hidden = false;
        });
    }

    window.addEventListener("scroll", requestFig1Paint, { passive: true });
    window.addEventListener("resize", function () {
      requestFig1Paint();
      drawStatic(true);
    });

    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () {
        start();
        requestFig1Paint();
        drawStatic(true);
      });
    } else {
      start();
    }
    requestFig1Paint();
    drawFig4();

    window.__fable5 = {
      progress: function () {
        return { fig1: fig1scroll.p };
      },
      raw: function () {
        return { fig1: fig1scroll.raw };
      },
      manual: function () {
        return { fig1: fig1scroll.manual };
      },
      state: function () {
        return {
          shatter: fig1.shatter,
          mant: fig2mant,
          filter: fig3filter,
          mode: fig1.mode,
          fig2: fig2mant,
          fig3: fig3filter,
          fig4: 1
        };
      }
    };
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bind);
  else bind();
})();
