/* Four borderless figures for the Fable-5 audit.
   Palette and type match alessandroferrari.live.
   Data: /files/fable5_viz_data.json */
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

  function ulpHalfLog(logw, mantBits) {
    var w = Math.pow(10, logw);
    if (!(w > 0)) return -12;
    var e = Math.floor(Math.log2(w));
    return Math.log10(Math.pow(2, e - mantBits - 1));
  }

  function rawProgress(rect, vh) {
    /* 0 as the plate enters the reading band; 1 once it sits in view. */
    var start = vh * 0.78;
    var end = vh * 0.10;
    return clamp((start - rect.top) / (start - end), 0, 1);
  }

  var scroll = {
    fig1: { raw: 0, p: 0, manual: false },
    fig2: { raw: 0, p: 0, manual: false },
    fig3: { raw: 0, p: 0, manual: false },
    fig4: { raw: 0, p: 0, manual: false }
  };

  /* ---------- FIG_001: 3D ink cloud ---------- */
  var cloud = null;
  var fig1 = {
    yaw: 0.55,
    pitch: 0.28,
    vyaw: 0.0024,
    vpitch: 0,
    dragging: false,
    lastX: 0,
    lastY: 0,
    startX: 0,
    startY: 0,
    axis: null,
    shatter: 0,
    shatterTo: 0,
    zoom: 0,
    zoomTo: 0,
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
    var yaw = fig1.yaw + scroll.fig1.p * 0.42;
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
        if (scroll.fig1.manual && btn.getAttribute("aria-pressed") === "true" && next !== "zoom") {
          scroll.fig1.manual = false;
          return;
        }
        scroll.fig1.manual = true;
        if (next === "zoom") {
          fig1.zoomTo = fig1.zoomTo > 0.5 ? 0 : 1;
        } else {
          fig1.mode = next;
          fig1.shatterTo = next === "bf16" ? 1 : 0;
        }
        syncFig1Tabs();
      });
    });
  }

  function syncFig1Tabs() {
    document.querySelectorAll("[data-fig1]").forEach(function (b) {
      var key = b.getAttribute("data-fig1");
      var on = key === "zoom" ? fig1.zoomTo > 0.5 : key === fig1.mode;
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  /* ---------- FIG_002: staircase canyon ---------- */
  var fig2 = { mant: 10, mantTo: 10 };

  function drawFig2(data) {
    var canvas = $("fig2-cloud");
    if (!canvas || !data) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    var mobile = w < 520;
    var pts = data.deadzone_points_log10;
    var left = mobile ? 36 : 52;
    var right = w - (mobile ? 10 : 18);
    var top = mobile ? 28 : 34;
    var bot = h - (mobile ? 36 : 40);
    var xmin = -5.05, xmax = -0.22, ymin = -8.05, ymax = -3.85;
    function X(v) { return left + (v - xmin) / (xmax - xmin) * (right - left); }
    function Y(v) { return bot - (v - ymin) / (ymax - ymin) * (bot - top); }

    hair(ctx, left, bot, right, bot, RULE);
    hair(ctx, left, top, left, bot, RULE);

    var ticksX = mobile ? [-4, -3, -2, -1] : [-5, -4, -3, -2, -1];
    ticksX.forEach(function (t) {
      hair(ctx, X(t), bot, X(t), bot + 4, RULE);
      fira(ctx, String(t), X(t), bot + 14, ink(0.42), "center", 11);
    });
    [-8, -7, -6, -5, -4].forEach(function (t) {
      hair(ctx, left - 4, Y(t), left, Y(t), RULE);
      fira(ctx, String(t), left - 7, Y(t), ink(0.42), "right", 11);
    });
    inter(ctx, "log10 |W|", (left + right) / 2, h - 10, ink(0.5), "center", 12, 200);
    ctx.save();
    ctx.translate(mobile ? 11 : 14, (top + bot) / 2);
    ctx.rotate(-Math.PI / 2);
    inter(ctx, "log10 |ΔW|", 0, 0, ink(0.5), "center", 12, 200);
    ctx.restore();

    var mant = fig2.mant;
    ctx.beginPath();
    var started = false;
    var k, lx, ly;
    for (k = 0; k <= 480; k++) {
      lx = xmin + (xmax - xmin) * k / 480;
      ly = ulpHalfLog(lx, mant);
      if (ly < ymin - 0.05 || ly > ymax + 0.05) { started = false; continue; }
      if (!started) { ctx.moveTo(X(lx), Y(clamp(ly, ymin, ymax))); started = true; }
      else ctx.lineTo(X(lx), Y(clamp(ly, ymin, ymax)));
    }
    ctx.strokeStyle = RED;
    ctx.lineWidth = 1.15;
    ctx.stroke();

    var zeroed = 0;
    var i, p, surv, px, py, settled;
    settled = Math.abs(fig2.mant - fig2.mantTo) < 0.02;
    for (i = 0; i < pts.length; i++) {
      p = pts[i];
      if (settled) surv = fig2.mantTo >= 9.5 ? p[3] : p[2];
      else surv = p[1] >= ulpHalfLog(p[0], fig2.mant);
      if (!surv) zeroed++;
      px = X(p[0]);
      py = Y(p[1]);
      ctx.beginPath();
      ctx.fillStyle = surv ? ink(0.62) : red(0.26);
      ctx.arc(px, py, surv ? 1.35 : 1.2, 0, Math.PI * 2);
      ctx.fill();
    }

    var zeroY = bot - 12;
    if (!mobile) {
      inter(ctx, "half-ULP staircase", right - 2, clamp(Y(ulpHalfLog(-0.85, mant)) - 16, top + 12, bot - 20), RED, "right", 13, 400);
      inter(ctx, "survived the cast", X(-4.85), Y(-4.02), ink(0.7), "left", 13, 200);
      inter(ctx, "snapped back to zero", X(-4.85), zeroY, red(0.85), "left", 13, 200);
    } else {
      inter(ctx, "survived", X(-4.9), Y(-4.05), ink(0.7), "left", 12, 200);
    }

    var readout = $("fig2-readout");
    if (readout) {
      var pct = (100 * zeroed / pts.length).toFixed(1);
      readout.textContent = (fig2.mant >= 8.5 ? "F16" : "BF16") +
        " · " + pct + "% of the 4,000-point sample sits below the staircase";
    }
  }

  /* ---------- FIG_003: subspace halo ---------- */
  var fig3filter = "f16";
  var fig3morph = 0;

  function drawFig3(data) {
    var canvas = $("fig3-cloud");
    if (!canvas || !data) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    var mobile = w < 520;
    var left = mobile ? 28 : 46;
    var right = w - (mobile ? 12 : 22);
    var top = mobile ? 26 : 32;
    var bot = h - (mobile ? 34 : 38);
    var xmin = 0.12, xmax = 1.18, ymin = -0.06, ymax = 0.82;
    function X(v) { return left + (v - xmin) / (xmax - xmin) * (right - left); }
    function Y(v) { return bot - (v - ymin) / (ymax - ymin) * (bot - top); }

    var ox = X(1), oy = Y(0);
    var sx = (right - left) / (xmax - xmin);
    var sy = (bot - top) / (ymax - ymin);
    [0.15, 0.30, 0.45, 0.60].forEach(function (rad) {
      ctx.strokeStyle = RULE;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.ellipse(ox, oy, rad * sx, rad * sy, 0, Math.PI, Math.PI * 1.5);
      ctx.stroke();
    });
    hair(ctx, ox - 11, oy, ox + 11, oy, ink(0.55));
    hair(ctx, ox, oy - 11, ox, oy + 11, ink(0.55));
    inter(ctx, "ideal rank-32 LoRA", ox - 10, oy + (mobile ? 18 : 22), ink(0.62), "right", mobile ? 11 : 13, 200);

    var rows = data.subspace_rows_normalized;
    var i, x, y, t, showF16, showBF16, morphing;
    morphing = !scroll.fig3.manual;
    showF16 = fig3filter !== "bf16" || morphing;
    showBF16 = fig3filter !== "f16" || (morphing && fig3morph > 0.02);

    if (showF16) {
      for (i = 0; i < rows.f16.length; i++) {
        ctx.beginPath();
        ctx.fillStyle = ink(morphing ? 0.55 : 0.72);
        ctx.arc(X(rows.f16[i][0]), Y(rows.f16[i][1]), mobile ? 2.0 : 2.4, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    if (showBF16) {
      t = morphing ? fig3morph : 1;
      for (i = 0; i < rows.bf16.length; i++) {
        x = lerp(rows.f16[i][0], rows.bf16[i][0], t);
        y = lerp(rows.f16[i][1], rows.bf16[i][1], t);
        ctx.beginPath();
        ctx.fillStyle = t < 0.2 ? ink(0.72) : red(0.28 + 0.40 * t);
        ctx.arc(X(x), Y(y), mobile ? 2.1 : 2.5, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    function centroid(list) {
      var cx = 0, cy = 0, n;
      for (n = 0; n < list.length; n++) { cx += list[n][0]; cy += list[n][1]; }
      return { x: cx / list.length, y: cy / list.length };
    }
    var cB = centroid(rows.bf16);
    var cF = centroid(rows.f16);

    if (showBF16 && (!morphing || fig3morph > 0.35)) {
      var bx = X(lerp(cF.x, cB.x, morphing ? fig3morph : 1));
      var by = Y(lerp(cF.y, cB.y, morphing ? fig3morph : 1));
      var lx = mobile ? 10 : 18;
      var ly = mobile ? 18 : 22;
      hair(ctx, lx + (mobile ? 78 : 118), ly + 4, bx - 8, by - 6, red(0.45));
      inter(ctx, mobile ? "BF16 · 58.5% outside" : "BF16 · 58.5% of squared norm outside the plane", lx, ly, RED, "left", mobile ? 12 : 13, 400);
    }
    if (showF16) {
      var fx = X(cF.x), fy = Y(cF.y);
      var tx = left + 8;
      var ty = Y(0.16);
      hair(ctx, tx + (mobile ? 92 : 148), ty, fx - 10, fy + 8, ink(0.35));
      inter(ctx, mobile ? "F16 · 6.0% outside" : "F16 · 6.0% outside the plane", tx, ty, ink(0.78), "left", mobile ? 12 : 13, 400);
    }

    inter(ctx, "in-subspace / true norm", (left + right) / 2, h - 10, ink(0.48), "center", 12, 200);
    ctx.save();
    ctx.translate(mobile ? 11 : 14, (top + bot) / 2);
    ctx.rotate(-Math.PI / 2);
    inter(ctx, "orthogonal / true norm", 0, 0, ink(0.48), "center", 12, 200);
    ctx.restore();
  }

  /* ---------- FIG_004: stems and noise floor ---------- */
  var fig4p = 0;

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
    var stemTop = 28;
    var stemBot = mobile ? h * 0.40 : h * 0.46;
    function Y(v) { return stemBot - (v / 1.18) * (stemBot - stemTop); }

    hair(ctx, pad, Y(0), w - pad, Y(0), RULE);
    hair(ctx, pad, Y(1), w - pad, Y(1), RULE);
    fira(ctx, "0.50", w - pad, Y(0.5), ink(0.4), "right", 11);

    var slot = (w - pad * 2) / quants.length;
    quants.forEach(function (q, i) {
      var local = span(fig4p, 0.10 + i * 0.035, 0.48 + i * 0.03);
      var x = pad + slot * i + slot * 0.5;
      var yFull = Y(q[1]);
      var y = lerp(Y(0), yFull, local);
      hair(ctx, x, Y(0), x, y, q[2] ? ink(0.82) : red(0.88), 1.15);
      if (local > 0.04) {
        ctx.beginPath();
        ctx.fillStyle = q[2] ? INK : RED;
        ctx.arc(x, y, mobile ? 3.1 : 3.6, 0, Math.PI * 2);
        ctx.fill();
      }
      if (local > 0.82) {
        fira(ctx, q[1].toFixed(3), x, yFull - 12, q[2] ? ink(0.7) : red(0.9), "center", mobile ? 9 : 11);
      }
      fira(ctx, q[0], x, stemBot + 16, ink(0.55), "center", mobile ? 8 : 11);
    });
    inter(ctx, mobile ? "matched projection" : "matched projection, blk.3.attn_k", pad, 12, ink(0.55), "left", 12, 200);

    var divY = stemBot + (mobile ? 36 : 40);
    hair(ctx, pad, divY, w - pad, divY, RULE);

    var by = divY + 28;
    inter(ctx, "95% KLD, signal against noise", pad, by, ink(0.55), "left", 12, 200);
    var maxK = 0.1719;
    var barW = w - pad * 2;
    function strip(y, val, name, color, t) {
      var ww = (val / maxK) * barW * t;
      hair(ctx, pad, y + 10, pad + barW, y + 10, RULE);
      ctx.fillStyle = color;
      ctx.fillRect(pad, y + 6, ww, 8);
      inter(ctx, name, pad, y - 4, ink(0.72), "left", 13, 200);
      if (t > 0.92) fira(ctx, val.toFixed(4), pad + barW, y - 4, ink(0.55), "right", 11);
    }
    strip(by + 28, 0.1719, "Q4_K_M noise  ·  2.8×", red(0.78), span(fig4p, 0.46, 0.64));
    strip(by + 70, 0.0604, "LoRA vs base Q8_0  ·  1×", ink(0.78), span(fig4p, 0.52, 0.70));

    var ly = by + 112;
    inter(ctx, "LiveCodeBench v6, Q8_0", pad, ly, ink(0.55), "left", 12, 200);
    var trio = [
      ["Base", 75, ink(0.78)],
      ["Fixed FP32", 74, ink(0.78)],
      ["Shipped Unsloth", 60, red(0.82)]
    ];
    trio.forEach(function (row, i) {
      var t = span(fig4p, 0.60 + i * 0.04, 0.78 + i * 0.03);
      var y = ly + 22 + i * (mobile ? 28 : 26);
      var ww = (row[1] / 175) * (barW - (mobile ? 78 : 92)) * t;
      hair(ctx, pad, y + 8, pad + barW - (mobile ? 78 : 92), y + 8, RULE);
      ctx.fillStyle = row[2];
      ctx.fillRect(pad, y + 4, ww, 8);
      inter(ctx, row[0], pad, y - 6, ink(0.7), "left", 12, 200);
      if (t > 0.92) fira(ctx, row[1] + "/175", w - pad, y + 8, ink(0.6), "right", 11);
    });
  }

  function setPressed(selector, attr, value) {
    document.querySelectorAll(selector).forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute(attr) === value ? "true" : "false");
    });
  }

  function applyScroll(data) {
    var p1 = scroll.fig1.p;
    var p2 = scroll.fig2.p;
    var p3 = scroll.fig3.p;
    var p4 = scroll.fig4.p;

    if (!scroll.fig1.manual) {
      fig1.shatterTo = p1 <= 0.22 ? 0 : (p1 >= 0.72 ? 1 : span(p1, 0.22, 0.72));
      fig1.mode = fig1.shatterTo > 0.5 ? "bf16" : "intact";
      syncFig1Tabs();
    }
    if (!scroll.fig2.manual) {
      fig2.mantTo = p2 <= 0.20 ? 10 : (p2 >= 0.75 ? 7 : lerp(10, 7, span(p2, 0.20, 0.75)));
      setPressed("[data-fig2]", "data-fig2", fig2.mantTo > 8.5 ? "f16" : "bf16");
    }
    if (!scroll.fig3.manual) {
      fig3morph = p3 <= 0.18 ? 0 : (p3 >= 0.75 ? 1 : span(p3, 0.18, 0.75));
      fig3filter = fig3morph < 0.08 ? "f16" : "all";
      setPressed("[data-fig3]", "data-fig3", fig3filter === "f16" ? "f16" : "all");
    }
    fig4p = p4;

    if (reduceMotion) {
      fig1.shatter = fig1.shatterTo;
      fig1.zoom = fig1.zoomTo;
      fig2.mant = fig2.mantTo;
    } else {
      fig1.shatter += (fig1.shatterTo - fig1.shatter) * 0.18;
      fig1.zoom += (fig1.zoomTo - fig1.zoom) * 0.16;
      fig2.mant += (fig2.mantTo - fig2.mant) * 0.18;
      if (Math.abs(fig1.shatterTo - fig1.shatter) < 0.002) fig1.shatter = fig1.shatterTo;
      if (Math.abs(fig1.zoomTo - fig1.zoom) < 0.002) fig1.zoom = fig1.zoomTo;
      if (Math.abs(fig2.mantTo - fig2.mant) < 0.01) fig2.mant = fig2.mantTo;
      if (!scroll.fig1.manual && p1 <= 0.22) fig1.shatter = 0;
      if (!scroll.fig1.manual && p1 >= 0.72 && fig1.shatter > 0.94) fig1.shatter = 1;
      if (!scroll.fig2.manual && p2 <= 0.20) fig2.mant = 10;
      if (!scroll.fig2.manual && p2 >= 0.75 && fig2.mant < 7.25) fig2.mant = 7;
    }

    if (!fig1.dragging) {
      fig1.yaw += fig1.vyaw;
      fig1.pitch += fig1.vpitch;
      fig1.vyaw *= 0.985;
      fig1.vpitch *= 0.92;
      if (Math.abs(fig1.vyaw) < 0.0024) fig1.vyaw = fig1.vyaw < 0 ? -0.0024 : 0.0024;
      fig1.pitch = clamp(fig1.pitch, -0.85, 0.85);
    }

    drawFig1();
    if (data) {
      drawFig2(data);
      drawFig3(data);
    }
    drawFig4();
  }

  function sampleProgress() {
    var vh = window.innerHeight || 1;
    var ids = { fig1: "FIG_001", fig2: "FIG_002", fig3: "FIG_003", fig4: "FIG_004" };
    var key, el, rect;
    for (key in ids) {
      el = $(ids[key]);
      if (!el) continue;
      rect = el.getBoundingClientRect();
      scroll[key].raw = reduceMotion ? 1 : rawProgress(rect, vh);
      if (reduceMotion) scroll[key].p = 1;
      else scroll[key].p += (scroll[key].raw - scroll[key].p) * 0.22;
      el.setAttribute("data-scroll-p", scroll[key].p.toFixed(3));
      el.setAttribute("data-scroll-manual", scroll[key].manual ? "1" : "0");
    }
  }

  function bind() {
    var data = null;
    buildCloud();
    bindFig1();
    if (reduceMotion) {
      fig1.shatter = 1;
      fig1.shatterTo = 1;
      fig1.mode = "bf16";
      fig2.mant = 7;
      fig2.mantTo = 7;
      fig3morph = 1;
      fig3filter = "all";
      fig4p = 1;
    }

    document.querySelectorAll("[data-fig2]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var next = btn.getAttribute("data-fig2");
        if (scroll.fig2.manual && btn.getAttribute("aria-pressed") === "true") {
          scroll.fig2.manual = false;
          return;
        }
        scroll.fig2.manual = true;
        fig2.mantTo = next === "f16" ? 10 : 7;
        setPressed("[data-fig2]", "data-fig2", next);
      });
    });
    document.querySelectorAll("[data-fig3]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var next = btn.getAttribute("data-fig3");
        if (scroll.fig3.manual && btn.getAttribute("aria-pressed") === "true") {
          scroll.fig3.manual = false;
          return;
        }
        scroll.fig3.manual = true;
        fig3filter = next;
        fig3morph = next === "f16" ? 0 : 1;
        setPressed("[data-fig3]", "data-fig3", fig3filter);
      });
    });

    function start() {
      fetch("/files/fable5_viz_data.json")
        .then(function (r) { return r.json(); })
        .then(function (json) {
          data = json;
        })
        .catch(function () {
          var note = $("fig-error");
          if (note) note.hidden = false;
        });
    }

    function frame() {
      sampleProgress();
      applyScroll(data);
      requestAnimationFrame(frame);
    }

    if (document.fonts && document.fonts.ready) document.fonts.ready.then(start);
    else start();
    requestAnimationFrame(frame);

    window.__fable5 = {
      progress: function () {
        return {
          fig1: scroll.fig1.p,
          fig2: scroll.fig2.p,
          fig3: scroll.fig3.p,
          fig4: scroll.fig4.p
        };
      },
      raw: function () {
        return {
          fig1: scroll.fig1.raw,
          fig2: scroll.fig2.raw,
          fig3: scroll.fig3.raw,
          fig4: scroll.fig4.raw
        };
      },
      manual: function () {
        return {
          fig1: scroll.fig1.manual,
          fig2: scroll.fig2.manual,
          fig3: scroll.fig3.manual
        };
      },
      state: function () {
        return {
          shatter: fig1.shatter,
          mant: fig2.mant,
          morph: fig3morph,
          fig4: fig4p,
          filter: fig3filter,
          mode: fig1.mode
        };
      }
    };
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bind);
  else bind();
})();
