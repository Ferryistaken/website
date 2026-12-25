---
layout: post
title: "Re: Qwen4-35B-A3B-Fable-5-Coding-Distilled"
date: 2026-12-23T12:00:00Z
tags: [ai]
description: A weight-space audit and coding eval of the Fable-5 Qwen4 distill. The default Q4_K_M lost most of a light LoRA to a BF16 merge. The later 2-bit files kept it in F16.
words: 1458
---

I spent a few days checking [`banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF`](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF). HEAD is `bc7cb79215`. The repo has about 792,000 downloads. A [`@HuggingModels` post](https://x.com/HuggingModels/status/2131980690451517713) about it has 447,000 views and 5,500 bookmarks. Shipping a local coding model is cheap now. Checking one still takes the adapter, the merge script, and a weekend.

`banyohavlusu23` published both. `adapter_bf16.safetensors` and `merge_fable.py` are why this audit is possible. I am grateful for that. The rest of this post is the check.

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
  <p class="fig-kicker">35B model vs. 1.4B LoRA vs. what vanished</p>
  <canvas id="fig1-cloud" role="img" aria-label="Interactive three-dimensional ink cloud of the 35B model. Pale graphite marks are the untouched base. A charcoal core is the 4 percent LoRA. Scroll shatters 71.5 percent of that core into vermilion dust after the BF16 cast. Drag to rotate."></canvas>
  <p class="fig-tabs">
    <button type="button" data-fig1="intact" aria-pressed="true">FP32 LoRA (intact)</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig1="bf16" aria-pressed="false">After .bfloat16() cast (71.5% vanished)</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig1="zoom" aria-pressed="false">Zoom to the 4% LoRA</button>
  </p>
  <p class="fig-cap">35,000,000,000 parameters · 1,405,000,000 touched by LoRA · 71.5% snapped back to zero.<br>Drag the cloud to rotate it.</p>
</figure>

## What was trained

The base is [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B) at revision `c93e56b887`. The adapter is rank 32, alpha 32, scale 1.0. It has 250 LoRA pairs. After the GGUF conversion, 220 tensors carry the update, about 1.405B parameters. Across those matrices, median `|W|` is 0.0136 and median `|ΔW|` is 1.71×10⁻⁵.

That delta is small next to the weight. The interesting part is what happens when you add them and then store the sum in BF16.

## The BF16 merge

BF16 stores 7 mantissa bits. At `|W| ≈ 0.0136`, half an ULP of the base weight sits above `|ΔW|` for 71.59% of entries. After `(W + ΔW)` is rounded to BF16, those entries stay equal to the original base weight. I measured 71.53%. The cast does not fail because BF16 cannot write `1e-5` by itself. It fails because the sum is rounded back onto the BF16 grid of `W`.

I compared 74 stratified matrices: 11 layers, all 10 LoRA target types. Median directional projection `<D, ΔW> / ||ΔW||²` after the BF16 cast is 0.6646. The minimum is 0.5043, on `layers.3.self_attn.k_proj`. On that matrix, 58.5% of the rounded update's squared norm sits outside the rank-32 LoRA input subspace. The merge did not just shrink the adapter. It also rotated what was left.

<figure class="fig-break" id="FIG_002">
  <p class="fig-kicker">The mantissa teeth · 4,000 real (W, ΔW) samples</p>
  <canvas id="fig2-cloud" role="img" aria-label="A floating-point rounding grid around a base weight W. Four thousand real LoRA updates from layers.3.self_attn.k_proj rain onto the teeth, each measured in that weight’s own ULP. Samples inside the half-ULP capture band snap onto W."></canvas>
  <p class="fig-tabs">
    <button type="button" data-fig2="bf16" aria-pressed="true">BF16 · 7-bit teeth (78.3% trapped)</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig2="f16" aria-pressed="false">F16 · 10-bit teeth (24.6% trapped)</button>
  </p>
  <p class="fig-cap" id="fig2-readout">Loading the 4,000-point sample.</p>
  <p class="fig-cap">Each mark is a real |ΔW| from layers.3.self_attn.k_proj, divided by that weight’s own BF16 ULP. The vermilion band is the half-ULP capture interval. Marks inside it snap onto W. F16 teeth are eight times finer, so the same updates clear the ridge. Full-tensor zeroed fraction on this matrix is 78.47% in BF16.</p>
</figure>

<figure class="fig-break" id="FIG_003">
  <p class="fig-kicker">512 rotated filaments · real output channels</p>
  <canvas id="fig3-cloud" role="img" aria-label="All 512 output channels of layers.3.self_attn.k_proj drawn as hairline filaments from one anchor. F16 is a charcoal beam along the ideal rank-32 axis. BF16 fans upward into a vermilion arc."></canvas>
  <p class="fig-tabs">
    <button type="button" data-fig3="all" aria-pressed="true">Both</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig3="bf16" aria-pressed="false">BF16</button>
    <span class="fig-dot">·</span>
    <button type="button" data-fig3="f16" aria-pressed="false">F16</button>
  </p>
  <p class="fig-cap">Every filament is one real output channel. Angle is atan2 of orthogonal leakage over in-subspace norm; length is the channel’s true update norm. F16 stays a tight charcoal beam: 6.0% of squared norm leaks outside the rank-32 plane. BF16 fans to 58.5%.</p>
</figure>

The same FP32 sum stored as F16 keeps a median projection of 0.9969. F16 has more mantissa bits, and max `|W|` on these matrices is 3.44, well below 65,504.

`merge_and_unload()` does the same kind of cast when the base weights are BF16. This is a default-tooling problem.

## Two pipelines in one repo

The seven GGUFs were not built the same way.

The December 8 files are `Q4_K_M`, `IQ4_XS`, and `Q3_K_M`. Their GGUF header says `general.name: Merged_Bf16`. Raw projection on a quantized tensor mixes two errors: the merge, and the quantizer. So I subtracted a matching quantization of the base, `W_shipped - Q(W)`, on `blk.3.attn_k`. After that subtraction, `Q4_K_M` is 0.484, `IQ4_XS` is 0.515, and `Q3_K_M` is 0.527. Exact BF16 round-to-nearest on the same matrix is 0.504. Those three files match the BF16 merge.

The December 12–13 files are `Q8_0`, `Q6_K`, `IQ2_XS`, and `IQ2_XXS`. They were built on Unsloth backbones. All 220 LoRA tensors stayed in F16. Their projections sit at 0.988–1.002. That is why the 2-bit quants kept more of the fine-tune than the default 4-bit `Q4_K_M`.

One timeline note. `merge_fable.py` was committed on December 21, and it uses the same `.bfloat16()` cast. I am not claiming that script produced the December 8 files. I am saying the December 8 tensors match that cast, and the later script repeats it.

<figure class="fig-break" id="FIG_004">
  <p class="fig-kicker">The two pipelines and the 4-bit noise floor</p>
  <canvas id="fig4-plate" role="img" aria-label="Seven equal-height stipple columns for the shipped GGUFs, eroded where matched projection falls, above nested stipple circles whose areas follow 95 percent KLD, and LiveCodeBench v6 scores for the Q8_0 trio."></canvas>
  <p class="fig-cap">Each column is one shipped GGUF. The kept fraction of the ink is that file’s matched projection on blk.3.attn_k. December 12–13 files stay solid. December 8 files are half eaten. Below the rule, the vermilion cloud is Q4_K_M noise at 0.1719, area 2.8 times the charcoal LoRA core at 0.0604. LiveCodeBench v6 on Q8_0: Base 75, Fixed FP32 74, Shipped Unsloth 60, out of 175.</p>
</figure>

<p class="fig-cap" id="fig-error" hidden>The figure data did not load. The numbers in the text still stand.</p>
<script src="/files/fable5_figures.js" defer></script>

The usual objection is quantization noise. On the Q4_K tensors inside shipped `Q4_K_M`, `||W_gguf - W||_F` is 84× to 117× `||ΔW||_F`. That noise is large. After you subtract `Q(W)`, the remaining projection still matches BF16. A one-variable rebuild makes the same point from the other side.

## A fixed Q4_K_M

I merged the adapter in FP32 and quantized with the same 911-tensor layout as shipped `Q4_K_M`. Call that file `Fixed Q4_K_M`. Raw projection comes back to 0.9935. Matched projection is 0.9974. The only intended change is the merge dtype.

Stages 1–3 ran on one A100-80GB with `llama.cpp` `b73db588ec6e`.

On 164 coding tasks, teacher-forced against `Shipped Q8_0`, `Fixed Q4_K_M` moves closer at each step I compared. 95% KLD goes 0.2398 → 0.1594 → 0.1557. Top-1 agreement goes 96.37% → 96.77% → 96.83%. The logits move toward the F16-merged 8-bit file.

The evals also need a scale. 4-bit noise is larger than this LoRA. `Base Q4_K_M` vs `Base Q8_0` has 95% KLD 0.1719 and RMS `Δp` 9.56%. `Shipped Q8_0` vs `Base Q8_0` has 0.0604 and 5.04%. The quantizer moves the next-token distribution about 2–3× more than the adapter does.

So HumanEval does not separate the two 4-bit merges. Greedy, non-thinking, `Fixed Q4_K_M` scores 138 on HumanEval and 130 on HumanEval+. Shipped `Q4_K_M` scores 137 and 127. Those are tied within noise. Both trail `Base Q4_K_M` at 143 and 138, the same way `Shipped Q8_0` at 134 and 124 trails `Base Q8_0` at 145 and 139. On this LoRA, at this rank, HumanEval is the wrong place to look for the merge bug.

## Thinking mode

Stages 4–6 use `Q8_0` and greedy decoding.

HumanEval and HumanEval+, 82 even-ID tasks, `max_tokens=2048`:

- `Base Q8_0`: 81/82 (98.8%) and 77/82 (93.9%). It entered thinking on 80/82.
- `Shipped Q8_0`: 76/82 (92.7%) and 72/82 (87.8%). It entered thinking on 58/82.
- `Fixed FP32 Q8_0`, a clean `Base-Q8_0` plus the FP32-merged LoRA: 77/82 (93.9%) and 71/82 (86.6%). It entered thinking on 53/82.

LiveCodeBench v6, all 175 problems, `max_tokens=4096`:

- `Base Q8_0`: 75/175 (42.9%). Easy 42/43, medium 25/52, hard 8/80. Truncated 99/175.
- `Fixed FP32 Q8_0`: 74/175 (42.3%). Easy 42/43, medium 25/52, hard 7/80. Truncated 51/175. About 29% faster. Effectively tied with base, 11–12 on the paired disagreements.
- `Shipped Q8_0`: 60/175 (34.3%). Easy 37/43, medium 19/52, hard 4/80. Truncated 59/175. It loses 18–4 to `Fixed FP32 Q8_0` and 21–6 to `Base Q8_0`.

The LiveCodeBench gap is real. It is not the BF16 merge.

`Shipped Q8_0` already kept its LoRA tensors in F16, at about 1.00. The 8-point drop against `Fixed FP32 Q8_0` comes from the other differences in the shipped Unsloth GGUF: the Unsloth backbone, a `tokenizer.chat_template` that puts `<think>` inside `{%- generation -%}`, and a different tensor-type layout. The shipped file has F16: 221, BF16: 22, Q8_0: 333. The clean `Q8_0` I built has Q8_0: 553.

If you only read the weight audit, you would think the December 12–13 files were fine. On LiveCodeBench, shipped `Q8_0` is not fine. Those are two different bugs.

## What I would change

For the merge:

1. Quantize from the FP32 sum. Do not store BF16 first.
2. If you keep a dense merged checkpoint, use F16 when `max(|W|)` is safely below 65,504.
3. If the file has to be BF16, use stochastic rounding.

This has come up before. [huggingface/peft#1388](https://github.com/huggingface/peft/issues/1388) and [#2502](https://github.com/huggingface/peft/issues/2502) both show `merge_and_unload()` changing a BF16 model. [AI-Hypercomputer/maxdiffusion#513](https://github.com/AI-Hypercomputer/maxdiffusion/pull/513) measured about half a LoRA delta lost to BF16 round-to-nearest. [unslothai/unsloth#21931](https://github.com/unslothai/unsloth/issues/21931) added optional stochastic rounding for the same reason.

For this repo, I would also keep the chat template and the tensor-type layout fixed when comparing a fine-tune to its base. Otherwise LiveCodeBench is measuring the packaging.

## The script

The weight checks use HTTP range requests against the public GGUFs and the base shards. You do not need to download every quant to repeat them. The script is [`lora_merge_audit.py`](/files/lora_merge_audit.py):

```bash
curl -O https://alessandroferrari.live/files/lora_merge_audit.py
```

`banyohavlusu23` shipped the adapter and the merge script. That is the part that made a public check possible. The download count moved faster than the check. That is the part I wanted to write down.
