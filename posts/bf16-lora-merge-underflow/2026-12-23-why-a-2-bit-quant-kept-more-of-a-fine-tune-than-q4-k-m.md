---
layout: post
title: "Re: Qwen4-35B-A3B-Fable-5-Coding-Distilled"
date: 2026-12-23T12:00:00Z
tags: [ai]
description: Weight-space audit and coding eval of the Fable-5 Qwen4 distill. The default Q4_K_M lost half of its LoRA to a BF16 merge, the later 2-bit GGUFs kept it in F16, and the shipped Q8_0 drops 8 points on LiveCodeBench v6 from packaging differences.
words: 1545
---

[`banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF`](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF) (commit `bc7cb79215`) has about 792,000 downloads, and a [`@HuggingModels` post](https://x.com/HuggingModels/status/2131980690451517713) about it reached 447,000 views and 5,500 bookmarks. Auditing the weights and running coding evals shows two separate defects: the default 4-bit `Q4_K_M` lost roughly half of its LoRA update to a BF16 merge while the later 2-bit quantizations kept the full update in F16, and the shipped `Q8_0` drops 8 points on LiveCodeBench v6 because of its Unsloth packaging rather than the adapter.

`banyohavlusu23` published both `adapter_bf16.safetensors` and `merge_fable.py`. Having the adapter and merge script public is what made this audit possible, and I am grateful for that.

Figure 1 puts the scale of the merge loss in view: the LoRA touches 4% of the 35B-parameter model, and casting the merged sum to BF16 rounds 71.5% of those updated entries back to their original base weights.

<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/katex.min.css">
<style>
html, body { overflow-x: hidden; }
.fig-break{
  width: min(92vw, 840px);
  margin: 2.4rem 0 2.6rem;
  margin-left: 50%;
  transform: translateX(-50%);
  background: transparent;
  border: 0;
  padding: 0;
  max-width: 92vw;
  box-sizing: border-box;
}
.fig-break canvas{
  display: block;
  width: 100%;
  background: transparent;
  border: 0;
}
.fig-kicker{
  font-family: Inter, sans-serif;
  font-weight: 200;
  font-size: 14px;
  line-height: 1.45;
  color: #202423;
  margin: 0 0 8px;
  text-align: center;
}
.fig-tabs{
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: baseline;
  gap: 0 0.45em;
  margin: 10px 0 0;
  font-family: Inter, sans-serif;
  font-weight: 400;
  font-size: 14px;
  line-height: 1.7;
  color: #202423;
}
.fig-tabs button{
  appearance: none;
  background: none;
  border: 0;
  padding: 0;
  margin: 0;
  font: inherit;
  color: #202423;
  cursor: pointer;
  text-decoration: none;
}
.fig-tabs button[aria-pressed="true"]{
  color: #d01212;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.fig-tabs .fig-dot{ color: #202423; opacity: 0.45; }
.fig-cap{
  font-family: Inter, sans-serif;
  font-weight: 200;
  font-size: 14px;
  line-height: 1.55;
  color: #424644;
  margin: 10px auto 0;
  text-align: center;
  max-width: 60ch;
}
.fig-cap .fig-num{
  font-family: "Fira Code", ui-monospace, monospace;
  font-size: 11px;
  font-weight: 400;
}
#fig1-cloud{ height: 520px; cursor: grab; touch-action: pan-y; }
#fig1-cloud:active{ cursor: grabbing; }
#fig2-cloud{ height: 440px; }
#fig3-cloud{ height: 460px; }
#fig4-plate{ height: 620px; }
.math-block { margin: 1.25rem 0; overflow-x: auto; overflow-y: hidden; text-align: center; }
.katex { color: #202423; }
.katex-display { overflow-x: auto; overflow-y: hidden; padding: 0.25rem 0; margin: 0; }
@media (max-width: 640px){
  .fig-break{ width: min(92vw, 840px); }
  .fig-tabs{ font-size: 13px; }
  #fig1-cloud{ height: 380px; }
  #fig2-cloud{ height: 380px; }
  #fig3-cloud{ height: 400px; }
  #fig4-plate{ height: 784px; }
}
</style>

<figure class="fig-break" id="FIG_001">
  <p class="fig-kicker">Figure 1 · 35B base model vs. 1.4B LoRA vs. what rounded back to base</p>
  <canvas id="fig1-cloud" role="img" aria-label="Interactive three-dimensional ink cloud of the 35B model. Pale graphite marks are the untouched base. A charcoal core is the 4 percent LoRA. Scroll shatters 71.5 percent of that core into vermilion dust after the BF16 cast. Drag to rotate."></canvas>
  <p class="fig-tabs">
    <button type="button" data-fig1="intact" aria-pressed="true">FP32 LoRA (intact)</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig1="bf16" aria-pressed="false">After .bfloat16() cast (71.5% vanished)</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig1="zoom" aria-pressed="false">Zoom to the 4% LoRA</button>
  </p>
  <p class="fig-cap">35B base parameters, 1.405B updated by LoRA, 71.5% rounded back to base after .bfloat16(). Scroll to scrub; drag horizontally to rotate.</p>
</figure>

## What was trained

The base model is [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B) at revision `c93e56b887`. The LoRA adapter has rank $r = 32$, scaling factor $\alpha = 32$, and scale $\alpha / r = 1.0$ across 250 LoRA pairs. After GGUF conversion, it updates 220 weight matrices totaling 1.405B parameters.

For each updated weight matrix, let $W$ denote the base weights and $\Delta W = (\alpha / r) B A$ denote the exact low-rank update from the adapter matrices $A$ and $B$. Across the 220 updated matrices, the median base-weight magnitude $|W|$ is 0.0136 and the median update magnitude $|\Delta W|$ is $1.71 \times 10^{-5}$.

## The BF16 merge

BF16 stores 7 mantissa bits. Let $\operatorname{ULP}_{\text{BF16}}(W_{ij})$ denote one unit in the last place—the spacing between adjacent representable BF16 numbers at $W_{ij}$. Any update smaller than half an ULP rounds back to the original base weight under round-to-nearest:

<div class="math-block">$$|\Delta W_{ij}| < \frac{1}{2}\,\operatorname{ULP}_{\text{BF16}}(W_{ij}) \implies \operatorname{BF16}(W_{ij} + \Delta W_{ij}) = W_{ij}$$</div>

At $|W| \approx 0.0136$, that half-ULP threshold exceeds $|\Delta W|$ for 71.59% of entries. Measuring across the full adapter after casting $W + \Delta W$ to BF16 gives 71.53% of entries unchanged. Figure 2 shows this rounding grid directly on 4,000 real weights from `layers.3.self_attn.k_proj`, where 78.47% of the full tensor rounds back to $W$ in BF16.

<figure class="fig-break" id="FIG_002">
  <p class="fig-kicker">Figure 2 · BF16 and F16 rounding teeth on 4,000 real (W, ΔW) samples</p>
  <canvas id="fig2-cloud" role="img" aria-label="A floating-point rounding grid around a base weight W. Four thousand real LoRA updates from layers.3.self_attn.k_proj rain onto the teeth, each measured in that weight’s own ULP. Samples inside the half-ULP capture band snap onto W."></canvas>
  <p class="fig-tabs">
    <button type="button" data-fig2="bf16" aria-pressed="true">BF16 · 7-bit teeth (78.3% trapped)</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig2="f16" aria-pressed="false">F16 · 10-bit teeth (24.6% trapped)</button>
  </p>
  <p class="fig-cap" id="fig2-readout">Loading the 4,000-point sample.</p>
  <p class="fig-cap">4,000 sampled |ΔW| values from layers.3.self_attn.k_proj divided by each weight’s local BF16 ULP. Values inside the red half-ULP band round back to W.</p>
</figure>

To measure how much of the update survives in the intended direction, define the realized update $D = \operatorname{BF16}(W + \Delta W) - W$ and its directional projection $\rho$ onto $\Delta W$, using the Frobenius norm $\|\cdot\|_F$:

<div class="math-block">$$\rho = \frac{\langle D, \Delta W \rangle}{\|\Delta W\|_F^2}$$</div>

Across 74 stratified matrices (11 layers, all 10 LoRA target types), median $\rho$ after the BF16 cast is 0.6646, with a minimum of 0.5043 on `layers.3.self_attn.k_proj`.

Rounding also pushes $D$ outside the rank-32 input subspace spanned by the rows of $A$. Let $V_r$ be an orthonormal basis for that subspace, so $D_{\parallel} = D V_r V_r^\top$ is the component inside the subspace and $D_{\perp} = D - D_{\parallel}$ is the orthogonal component:

<div class="math-block">$$\text{leakage} = \frac{\|D_{\perp}\|_F^2}{\|D\|_F^2}$$</div>

On `layers.3.self_attn.k_proj`, 58.5% of the BF16 rounded update's squared norm falls outside the rank-32 subspace, compared to 6.0% in F16. Figure 3 plots all 512 output channels of that matrix as radiating filaments, showing F16 staying aligned with the rank-32 axis while BF16 fans off-axis.

<figure class="fig-break" id="FIG_003">
  <p class="fig-kicker">Figure 3 · All 512 output channels of layers.3.self_attn.k_proj</p>
  <canvas id="fig3-cloud" role="img" aria-label="All 512 output channels of layers.3.self_attn.k_proj drawn as hairline filaments from one anchor. F16 is a charcoal beam along the ideal rank-32 axis. BF16 fans upward into a vermilion arc."></canvas>
  <p class="fig-tabs">
    <button type="button" data-fig3="all" aria-pressed="true">Both</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig3="bf16" aria-pressed="false">BF16</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig3="f16" aria-pressed="false">F16</button>
  </p>
  <p class="fig-cap">Each filament is one output channel: angle is atan2(||D⊥||, ||D∥||) and radius is ||D|| / ||ΔW||. Out-of-subspace squared norm is 6.0% in F16 and 58.5% in BF16.</p>
</figure>

Storing the same FP32 sum in F16 preserves a median projection of 0.9969. F16 has 10 mantissa bits, and $\max |W|$ across these matrices is 3.44, well below F16's 65,504 limit.

`peft`'s `merge_and_unload()` performs the same BF16 cast whenever the base weights are loaded in BF16.

## Two pipelines in one repo

The seven GGUFs in the repository came from two different merge pipelines.

The December 8 files (`Q4_K_M`, `IQ4_XS`, `Q3_K_M`) have `general.name: Merged_Bf16` in their GGUF header. Comparing a quantized tensor $W_{\text{shipped}}$ directly against the unquantized base $W$ mixes merge error with quantization error, because on the `Q4_K` tensors inside shipped `Q4_K_M`, the quantization error $\|W_{\text{shipped}} - W\|_F$ is 84× to 117× larger than $\|\Delta W\|_F$. Subtracting a matching quantization of the base, $Q(W)$, cancels the shared quantization error:

<div class="math-block">$$D_{\text{matched}} = W_{\text{shipped}} - Q(W), \qquad \rho_{\text{matched}} = \frac{\langle D_{\text{matched}}, \Delta W \rangle}{\|\Delta W\|_F^2}$$</div>

On `blk.3.attn_k`, $\rho_{\text{matched}}$ is 0.484 for `Q4_K_M`, 0.515 for `IQ4_XS`, and 0.527 for `Q3_K_M`, matching exact BF16 round-to-nearest at 0.504.

The December 12–13 files (`Q8_0`, `Q6_K`, `IQ2_XS`, `IQ2_XXS`) were built on Unsloth backbones with all 220 LoRA tensors stored in F16. Their matched projections range from 0.988 to 1.002, which is why the 2-bit quantizations kept the fine-tune while the default 4-bit `Q4_K_M` lost half of it.

`merge_fable.py` was committed on December 21 and uses the same `.bfloat16()` cast. The December 8 tensors match that cast, and the December 21 script reproduces it.

Figure 4 summarizes both the two-pipeline split across all seven GGUFs (top) and how 4-bit quantization noise compares to the LoRA signal and LiveCodeBench v6 scores (bottom).

<figure class="fig-break" id="FIG_004">
  <p class="fig-kicker">Figure 4 · Matched projection across all seven GGUFs and the 4-bit noise floor</p>
  <canvas id="fig4-plate" role="img" aria-label="Seven equal-height stipple columns for the shipped GGUFs, eroded where matched projection falls, above nested stipple circles whose areas follow 95 percent KLD, and LiveCodeBench v6 scores for the Q8_0 trio."></canvas>
  <p class="fig-cap">Top: matched projection on blk.3.attn_k. Bottom: 95th-percentile KLD area comparison (Q4_K_M noise 0.1719 vs. LoRA 0.0604) and Q8_0 LiveCodeBench v6 scores out of 175.</p>
</figure>

<p class="fig-cap" id="fig-error" hidden>The figure data did not load. The numbers in the text still stand.</p>
<script src="/files/fable5_figures.js" defer></script>

## A fixed Q4_K_M

I merged the adapter in FP32 and quantized it using the exact 911-tensor layout of shipped `Q4_K_M`, producing `Fixed Q4_K_M`. Raw projection rose to 0.9935 and matched projection to 0.9974.

Stages 1–3 ran on one A100-80GB GPU with `llama.cpp` `b73db588ec6e`. To compare next-token distributions $p$ and $q$ across teacher-forced token positions $t = 1, \dots, N$, I measured both the 95th-percentile Kullback–Leibler divergence ($\text{KLD}$) and the root-mean-square probability shift ($\text{RMS } \Delta p$):

<div class="math-block">$$D_{\text{KL}}(p \,\|\, q) = \sum_{v} p_v \log \frac{p_v}{q_v}, \qquad \operatorname{RMS}(\Delta p) = \sqrt{\frac{1}{N}\sum_{t=1}^{N} \|p^{(t)} - q^{(t)}\|_2^2}$$</div>

On 164 coding tasks teacher-forced against `Shipped Q8_0`, `Fixed Q4_K_M` moves monotonically closer across the sequence `Base Q4_K_M` → `Shipped Q4_K_M` → `Fixed Q4_K_M`. 95th-percentile KLD drops from 0.2398 to 0.1594 to 0.1557, and top-1 token agreement rises from 96.37% to 96.77% to 96.83%.

At 4-bit, quantization noise exceeds the LoRA update. `Base Q4_K_M` vs. `Base Q8_0` has 95th-percentile KLD 0.1719 and $\text{RMS } \Delta p$ 9.56%, whereas `Shipped Q8_0` vs. `Base Q8_0` has 0.0604 and 5.04%. The 4-bit quantizer perturbs the next-token distribution 2.8× more than the adapter does, as shown in the nested circles of Figure 4.

Because quantization noise dominates at 4-bit, greedy non-thinking HumanEval does not separate the two merges. `Fixed Q4_K_M` scores 138 on HumanEval and 130 on HumanEval+; shipped `Q4_K_M` scores 137 and 127, a tie within noise. Both trail `Base Q4_K_M` (143 and 138), just as `Shipped Q8_0` (134 and 124) trails `Base Q8_0` (145 and 139).

## Thinking mode

Stages 4–6 ran on `Q8_0` with greedy decoding and thinking enabled.

On the 82 even-ID HumanEval and HumanEval+ tasks (`max_tokens=2048`):

- `Base Q8_0`: 81/82 (98.8%) and 77/82 (93.9%), thinking on 80/82.
- `Shipped Q8_0`: 76/82 (92.7%) and 72/82 (87.8%), thinking on 58/82.
- `Fixed FP32 Q8_0` (clean `Base Q8_0` plus FP32-merged LoRA): 77/82 (93.9%) and 71/82 (86.6%), thinking on 53/82.

On all 175 LiveCodeBench v6 problems (`max_tokens=4096`):

- `Base Q8_0`: 75/175 (42.9%): easy 42/43, medium 25/52, hard 8/80, truncated 99/175.
- `Fixed FP32 Q8_0`: 74/175 (42.3%): easy 42/43, medium 25/52, hard 7/80, truncated 51/175, ~29% faster. Paired disagreements with base are 11–12, a tie.
- `Shipped Q8_0`: 60/175 (34.3%): easy 37/43, medium 19/52, hard 4/80, truncated 59/175. It loses 18–4 to `Fixed FP32 Q8_0` and 21–6 to `Base Q8_0`.

The 8-point LiveCodeBench drop on `Shipped Q8_0` has a separate cause from the BF16 merge. `Shipped Q8_0` already kept its LoRA tensors in F16 at ~1.00 projection. Its drop comes from the Unsloth packaging: a different backbone, a `tokenizer.chat_template` that places `<think>` inside `{%- generation -%}`, and a mixed tensor layout (221 F16, 22 BF16, 333 `Q8_0` tensors vs. 553 `Q8_0` tensors in `Fixed FP32 Q8_0`).

## What to change

For the merge:

1. Quantize directly from the FP32 sum without casting to BF16 first.
2. If you write a dense merged checkpoint, store it in F16 whenever $\max |W|$ is well below 65,504.
3. If the checkpoint must be BF16, use stochastic rounding.

Prior reports documented the same rounding loss: [huggingface/peft#1388](https://github.com/huggingface/peft/issues/1388) and [#2502](https://github.com/huggingface/peft/issues/2502) on `merge_and_unload()`, [AI-Hypercomputer/maxdiffusion#513](https://github.com/AI-Hypercomputer/maxdiffusion/pull/513) measuring ~50% LoRA loss in BF16 round-to-nearest, and [unslothai/unsloth#21931](https://github.com/unslothai/unsloth/issues/21931) adding optional stochastic rounding.

When comparing a fine-tune to its base, keep the chat template and tensor-type layout identical so the benchmark measures the weights rather than the packaging.

## The script

The weight audit uses HTTP range requests against the public GGUFs and base shards, so you can reproduce it without downloading full models. Download [`lora_merge_audit.py`](/files/lora_merge_audit.py):

```bash
curl -O https://alessandroferrari.live/files/lora_merge_audit.py
```

<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/contrib/auto-render.min.js"></script>
<script defer>
(function () {
  function renderPostMath() {
    if (!window.renderMathInElement) return;
    renderMathInElement(document.body, {
      delimiters: [
        {left: "$$", right: "$$", display: true},
        {left: "$", right: "$", display: false}
      ],
      throwOnError: false
    });
  }
  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", renderPostMath);
  else
    renderPostMath();
})();
</script>
