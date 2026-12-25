/* FIG_001–FIG_004. Vanilla canvas. Data: /files/fable5_viz_data.json */
(function () {
  var INK = "#141413";
  var PAPER = "#faf9f6";
  var TEAL = "#1a7f5a";
  var TEAL_GLOW = "#2dd4bf";
  var RED = "#c93b2b";
  var RED_GLOW = "#ef4444";
  var SLATE = "#6b7280";
  var RULE = "#d9d4c8";
  var OBSIDIAN = "#0e1012";

  function $(id) { return document.getElementById(id); }

  function fit(canvas) {
    var dpr = Math.max(1, window.devicePixelRatio || 1);
    var rect = canvas.getBoundingClientRect();
    var w = Math.max(1, Math.round(rect.width));
    var h = Math.max(1, Math.round(rect.height));
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    var ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx: ctx, w: w, h: h };
  }

  function hair(ctx, x1, y1, x2, y2, color) {
    ctx.strokeStyle = color || RULE;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(Math.round(x1) + 0.5, Math.round(y1) + 0.5);
    ctx.lineTo(Math.round(x2) + 0.5, Math.round(y2) + 0.5);
    ctx.stroke();
  }

  function label(ctx, text, x, y, color, size, align) {
    ctx.fillStyle = color || INK;
    ctx.font = (size || 11) + "px 'Fira Code', ui-monospace, monospace";
    ctx.textAlign = align || "left";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x, y);
  }

  function ulpHalfLog(logw, mantBits) {
    var w = Math.pow(10, logw);
    if (!(w > 0)) return -12;
    var e = Math.floor(Math.log2(w));
    var half = Math.pow(2, e - mantBits - 1);
    return Math.log10(half);
  }

  function drawFig1(data) {
    var field = $("fig1-field");
    var ruler = $("fig1-ruler");
    if (!field || !ruler) return;

    var a = fit(field);
    var ctx = a.ctx, w = a.w, h = a.h;
    ctx.fillStyle = PAPER;
    ctx.fillRect(0, 0, w, h);

    var pad = 16;
    var cols = w < 520 ? 50 : 100;
    var rows = Math.ceil(5000 / cols);
    var gw = w - pad * 2;
    var gh = h - 36;
    var dx = gw / cols;
    var dy = gh / rows;
    var loraDots = 200; /* 4.0% of 5,000, matching 1.405B / 35B */
    for (var i = 0; i < 5000; i++) {
      var c = i % cols;
      var r = Math.floor(i / cols);
      var x = pad + c * dx + dx * 0.5;
      var y = 22 + r * dy + dy * 0.5;
      var lora = i >= 5000 - loraDots;
      ctx.beginPath();
      ctx.fillStyle = lora ? TEAL : "rgba(20,20,19,0.18)";
      ctx.arc(x, y, lora ? 1.7 : 1.15, 0, Math.PI * 2);
      ctx.fill();
    }
    label(ctx, "35,000M  ·  5,000 marks  ·  7M params each", pad, 12, SLATE, 10);
    label(ctx, "4.0% LoRA", w - pad, 12, TEAL, 10, "right");

    /* Real k_proj sample as the exploded callout strip */
    var pts = data.deadzone_points_log10;
    var insetY = h - 14;
    var insetX = pad;
    var insetW = w - pad * 2;
    var step = insetW / pts.length;
    for (var j = 0; j < pts.length; j++) {
      ctx.fillStyle = pts[j][2] ? TEAL : RED;
      ctx.fillRect(insetX + j * step, insetY, Math.max(0.6, step), 6);
    }

    var b = fit(ruler);
    ctx = b.ctx; w = b.w; h = b.h;
    ctx.fillStyle = PAPER;
    ctx.fillRect(0, 0, w, h);
    var left = 28, right = w - 16, top = 28, bot = h - 28;
    var x0 = -7, x1 = 0;
    function X(logv) { return left + (logv - x0) / (x1 - x0) * (right - left); }

    /* half-ULP dead zone for BF16 across the median octave */
    var medW = 0.0136;
    var e = Math.floor(Math.log2(medW));
    var half = Math.pow(2, e - 8);
    var ulp = Math.pow(2, e - 7);
    var f16ulp = Math.pow(2, e - 10);
    ctx.fillStyle = "rgba(201,59,43,0.12)";
    ctx.fillRect(X(Math.log10(1e-7)), top, X(Math.log10(half)) - X(Math.log10(1e-7)), bot - top);

    hair(ctx, left, bot, right, bot, INK);
    for (var p = -7; p <= 0; p++) {
      var xx = X(p);
      hair(ctx, xx, bot, xx, bot + 6, INK);
      label(ctx, "1e" + p, xx, bot + 16, SLATE, 10, "center");
    }

    function mark(val, name, color, y, align) {
      var xx = X(Math.log10(val));
      hair(ctx, xx, top + 8, xx, bot, color);
      label(ctx, name, xx, y, color, w < 520 ? 9 : 10, align || "center");
    }
    if (w < 520) {
      mark(f16ulp, "F16 ULP", TEAL, 12, "left");
      mark(1.71e-5, "|dW|", RED, 24, "left");
      mark(0.0136, "|W|", INK, 12, "center");
    } else {
      mark(f16ulp, "F16 ULP", TEAL, 12, "right");
      mark(1.71e-5, "median |dW|", RED, 12, "left");
      mark(half, "half-ULP", RED, h - 10, "left");
      mark(ulp, "BF16 ULP", SLATE, 24, "right");
      mark(0.0136, "median |W|", INK, 12, "center");
    }
  }

  function drawFig2(data, mode, t) {
    var canvas = $("fig2-cloud");
    if (!canvas) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    ctx.fillStyle = OBSIDIAN;
    ctx.fillRect(0, 0, w, h);

    var pts = data.deadzone_points_log10;
    var left = 42, right = w - 14, top = 18, bot = h - 32;
    var xmin = -5.1, xmax = -0.2, ymin = -8.1, ymax = -3.8;
    function X(v) { return left + (v - xmin) / (xmax - xmin) * (right - left); }
    function Y(v) { return bot - (v - ymin) / (ymax - ymin) * (bot - top); }

    ctx.strokeStyle = "rgba(250,249,246,0.08)";
    ctx.lineWidth = 1;
    for (var gx = -5; gx <= 0; gx++) hair(ctx, X(gx), top, X(gx), bot, "rgba(250,249,246,0.08)");
    for (var gy = -8; gy <= -4; gy++) hair(ctx, left, Y(gy), right, Y(gy), "rgba(250,249,246,0.08)");

    var mant = mode === "f16" ? 10 : 7;
    /* dead zone under the staircase */
    ctx.beginPath();
    var started = false;
    for (var i = 0; i <= 240; i++) {
      var lx = xmin + (xmax - xmin) * i / 240;
      var ly = ulpHalfLog(lx, mant);
      var yy = Y(Math.max(ymin, Math.min(ymax, ly)));
      if (!started) { ctx.moveTo(X(lx), bot); ctx.lineTo(X(lx), yy); started = true; }
      else ctx.lineTo(X(lx), yy);
    }
    ctx.lineTo(X(xmax), bot);
    ctx.closePath();
    ctx.fillStyle = "rgba(201,59,43,0.16)";
    ctx.fill();

    ctx.beginPath();
    started = false;
    for (var k = 0; k <= 400; k++) {
      var lx2 = xmin + (xmax - xmin) * k / 400;
      var ly2 = ulpHalfLog(lx2, mant);
      if (ly2 < ymin || ly2 > ymax) { started = false; continue; }
      if (!started) { ctx.moveTo(X(lx2), Y(ly2)); started = true; }
      else ctx.lineTo(X(lx2), Y(ly2));
    }
    ctx.strokeStyle = mode === "f16" ? TEAL_GLOW : RED_GLOW;
    ctx.lineWidth = 1.25;
    ctx.stroke();

    var zeroed = 0;
    for (var n = 0; n < pts.length; n++) {
      var surv = mode === "f16" ? pts[n][3] : pts[n][2];
      if (!surv) zeroed++;
      var px = X(pts[n][0]);
      var py = Y(pts[n][1]);
      ctx.beginPath();
      if (surv) {
        ctx.fillStyle = "rgba(45,212,191,0.85)";
        ctx.arc(px, py, 1.7, 0, Math.PI * 2);
      } else {
        ctx.fillStyle = "rgba(239,68,68,0.55)";
        ctx.arc(px, py, 1.35, 0, Math.PI * 2);
      }
      ctx.fill();
    }

    label(ctx, "log10 |W|", (left + right) / 2, h - 12, "rgba(250,249,246,0.7)", 10, "center");
    ctx.save();
    ctx.translate(12, (top + bot) / 2);
    ctx.rotate(-Math.PI / 2);
    label(ctx, "log10 |dW|", 0, 0, "rgba(250,249,246,0.7)", 10, "center");
    ctx.restore();

    var readout = $("fig2-readout");
    if (readout) {
      var pct = (100 * zeroed / pts.length).toFixed(1);
      var proj = mode === "f16" ? data.stats.proj_f16.toFixed(3) : data.stats.proj_bf16.toFixed(3);
      readout.textContent = (mode === "f16" ? "F16" : "BF16") +
        "   zeroed in this 4,000-point sample: " + pct + "%" +
        "   full-tensor projection: " + proj;
    }
  }

  function drawFig3(data, filter) {
    var canvas = $("fig3-cloud");
    if (!canvas) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    ctx.fillStyle = PAPER;
    ctx.fillRect(0, 0, w, h);
    var left = 46, right = w - 16, top = 18, bot = h - 34;
    var xmin = 0.2, xmax = 1.1, ymin = 0.0, ymax = 0.75;
    function X(v) { return left + (v - xmin) / (xmax - xmin) * (right - left); }
    function Y(v) { return bot - (v - ymin) / (ymax - ymin) * (bot - top); }

    for (var gx = 0.2; gx <= 1.05; gx += 0.2) hair(ctx, X(gx), top, X(gx), bot, RULE);
    for (var gy = 0; gy <= 0.7; gy += 0.1) hair(ctx, left, Y(gy), right, Y(gy), RULE);

    /* radial arcs from the ideal target */
    ctx.strokeStyle = "rgba(20,20,19,0.18)";
    [0.1, 0.25, 0.4, 0.55].forEach(function (rad) {
      ctx.beginPath();
      ctx.arc(X(1), Y(0), rad * (right - left) / (xmax - xmin), Math.PI, Math.PI * 1.5);
      ctx.stroke();
    });

    function cloud(rows, color) {
      for (var i = 0; i < rows.length; i++) {
        ctx.beginPath();
        ctx.fillStyle = color;
        ctx.arc(X(rows[i][0]), Y(rows[i][1]), 2.4, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    if (filter !== "f16") cloud(data.subspace_rows_normalized.bf16, "rgba(201,59,43,0.72)");
    if (filter !== "bf16") cloud(data.subspace_rows_normalized.f16, "rgba(26,127,90,0.78)");

    var tx = X(1), ty = Y(0);
    hair(ctx, tx - 8, ty, tx + 8, ty, INK);
    hair(ctx, tx, ty - 8, tx, ty + 8, INK);
    label(ctx, "ideal (1, 0)", tx - 6, ty - 12, INK, 10, "right");
    label(ctx, "in-subspace norm / true norm", (left + right) / 2, h - 12, SLATE, 10, "center");
    ctx.save();
    ctx.translate(12, (top + bot) / 2);
    ctx.rotate(-Math.PI / 2);
    label(ctx, "orthogonal leak / true norm", 0, 0, SLATE, 10, "center");
    ctx.restore();
  }

  function drawFig4() {
    var canvas = $("fig4-plate");
    if (!canvas) return;
    var a = fit(canvas);
    var ctx = a.ctx, w = a.w, h = a.h;
    ctx.fillStyle = PAPER;
    ctx.fillRect(0, 0, w, h);

    var quants = [
      ["IQ2_XXS", 0.994, true],
      ["IQ2_XS", 0.998, true],
      ["Q3_K_M", 0.527, false],
      ["IQ4_XS", 0.515, false],
      ["Q4_K_M", 0.484, false],
      ["Q6_K", 1.001, true],
      ["Q8_0", 1.001, true]
    ];
    var split = w < 640;
    var leftW = split ? w : w * 0.58;
    var pad = 18;
    var base = split ? h * 0.42 : h - 36;
    var top = 28;
    function Y(v) { return base - v / 1.15 * (base - top); }
    hair(ctx, pad, Y(0), leftW - 12, Y(0), INK);
    hair(ctx, pad, Y(1), leftW - 12, Y(1), "rgba(26,127,90,0.45)");
    hair(ctx, pad, Y(0.504), leftW - 12, Y(0.504), "rgba(201,59,43,0.45)");
    var slot = (leftW - pad - 16) / quants.length;
    quants.forEach(function (q, i) {
      var x = pad + slot * i + slot * 0.5;
      var y = Y(q[1]);
      hair(ctx, x, Y(0), x, y, q[2] ? TEAL : RED);
      ctx.beginPath();
      ctx.fillStyle = q[2] ? TEAL : RED;
      ctx.arc(x, y, 4.2, 0, Math.PI * 2);
      ctx.fill();
      label(ctx, q[1].toFixed(3), x, y - 11, INK, split ? 8 : 9, "center");
      if (split) {
        ctx.save();
        ctx.translate(x, base + 8);
        ctx.rotate(-Math.PI / 3);
        label(ctx, q[0], 0, 0, SLATE, 8, "right");
        ctx.restore();
      } else {
        label(ctx, q[0], x, base + 14, SLATE, 9, "center");
      }
    });
    label(ctx, "matched projection, blk.3.attn_k", pad, 12, SLATE, 10);

    var bx = split ? pad : leftW + 8;
    var by = split ? h * 0.58 : 36;
    var bw = split ? w - pad * 2 : w - leftW - 24;
    label(ctx, "signal vs noise, 95% KLD", bx, by, SLATE, 10);
    var maxK = 0.1719;
    function bar(y, val, name, color) {
      var ww = (val / maxK) * (bw - 8);
      ctx.fillStyle = color;
      ctx.fillRect(bx, y, ww, 16);
      label(ctx, name + "  " + val.toFixed(4), bx, y - 10, INK, 10);
    }
    bar(by + 28, 0.1719, "Q4_K_M noise", SLATE);
    bar(by + 64, 0.0604, "LoRA vs base Q8_0", TEAL);
    label(ctx, "noise is 2.8x the LoRA", bx, by + 92, RED, 10);

    var lcb = [["Base", 75, SLATE], ["Fixed", 74, TEAL], ["Shipped", 60, RED]];
    var ly = by + 118;
    label(ctx, "LiveCodeBench v6, Q8_0", bx, ly, SLATE, 10);
    lcb.forEach(function (row, i) {
      var y = ly + 18 + i * 22;
      var ww = (row[1] / 175) * (bw - 70);
      ctx.fillStyle = row[2];
      ctx.fillRect(bx, y, ww, 12);
      label(ctx, row[0] + "  " + row[1] + "/175", bx + ww + 6, y + 6, INK, 10);
    });
  }

  function bind() {
    var mode = "bf16";
    var filter = "all";
    var data = null;

    function redraw() {
      if (!data) return;
      drawFig1(data);
      drawFig2(data, mode);
      drawFig3(data, filter);
      drawFig4();
    }

    var toggle = $("fig2-toggle");
    if (toggle) {
      toggle.addEventListener("click", function () {
        mode = mode === "bf16" ? "f16" : "bf16";
        toggle.textContent = mode === "bf16" ? "BF16 · 7-bit mantissa" : "F16 · 10-bit mantissa";
        toggle.setAttribute("aria-pressed", mode === "f16" ? "true" : "false");
        if (data) drawFig2(data, mode);
      });
    }
    document.querySelectorAll("[data-fig3]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        filter = btn.getAttribute("data-fig3");
        document.querySelectorAll("[data-fig3]").forEach(function (b) {
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        if (data) drawFig3(data, filter);
      });
    });

    fetch("/files/fable5_viz_data.json")
      .then(function (r) { return r.json(); })
      .then(function (json) {
        data = json;
        redraw();
      })
      .catch(function () {
        var note = $("fig-error");
        if (note) note.hidden = false;
      });

    var timer = null;
    window.addEventListener("resize", function () {
      clearTimeout(timer);
      timer = setTimeout(redraw, 80);
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bind);
  else bind();
})();
