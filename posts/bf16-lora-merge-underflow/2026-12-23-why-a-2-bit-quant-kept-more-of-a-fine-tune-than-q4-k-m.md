---
layout: post
title: "Why a 2-Bit Quant Kept More of a Fine-Tune Than Q4_K_M"
date: 2026-12-23T12:00:00Z
tags: [ai]
description: A BF16 LoRA merge rounded away most of a light fine-tune. The 2-bit GGUFs kept it because they stored the adapter in F16.
words: 723
---

The default quant of a local coding model with 792,000 downloads kept less of its fine-tune than the 2-bit files beside it.

[`banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF`](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF) ships seven GGUFs of a rank-32 LoRA on `Qwen/Qwen4-35B-A3B`. On the default `Q4_K_M`, layer-3 attention kept about half to two-thirds of the adapter. `IQ2_XS` and `IQ2_XXS` kept 99–100%. A 2-bit quant should not preserve a fine-tune better than Q4_K_M. The difference is the merge.

## The merge

The adapter is light: rank 32, alpha 32. I measured 74 stratified matrices, 11 layers, all 10 LoRA target types. Median `|W|` is 0.0136. The median of the per-matrix median `|ΔW|` is 1.65×10⁻⁵.

BF16 has a 7-bit mantissa. At those magnitudes, half an ULP of `W` sits above `|ΔW|` for 71.59% of entries. Round-to-nearest after the add writes the original weight back.

The shipped merge does that cast. [`merge_fable.py`](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF/blob/main/merge_fable.py) accumulates in FP32, then stores BF16:

```python
merged = torch.addmm(w.float(), b.float(), a.float(), alpha=scale).bfloat16()
```

On the same 74 matrices, BF16 round-to-nearest zeroes 71.53% of the delta. What remains is a biased remnant. Median directional projection `<D, ΔW> / ||ΔW||²` is 0.665. Cosine similarity is 0.73. On attention and GatedDeltaNet the median projection is 0.63. The worst matrix, `layers.3.self_attn.k_proj`, keeps 0.504, so half the fine-tune is gone. Later layers keep more of the same delta. Shared-expert `down_proj` deltas are about twice as large, so BF16 keeps more of them: about 11% is lost. Store the same FP32 sum as F16, and the median projection is 0.997. F16 has a 10-bit mantissa, and max `|W|` on these matrices is 3.44, far below the 65,504 ceiling.

This is the default-tooling trap in `(W + ΔW).bfloat16()` and in `merge_and_unload()`. The arithmetic is ordinary. The cast is the bug.

## Seven GGUFs, and the Q4_K objection

The seven files split on that choice.

The December 8 quants — `Q4_K_M`, `IQ4_XS`, `Q3_K_M` — carry `general.name: Merged_Bf16`. On layer-3 attention, directional projection sits at 0.50–0.76, matching BF16 round-to-nearest. `ffn_down_shexp` sits near 0.90. `Q3_K_M` goes lower on `blk.3.attn_k` (0.203), where 3-bit noise is largest.

The December 12–13 quants — `Q8_0`, `Q6_K`, `IQ2_XS`, `IQ2_XXS` — were merged onto Unsloth backbones. All 220 LoRA tensors stayed in F16. Those projections sit at 0.988–1.014. The 2-bit files are smaller than `Q4_K_M` and still carry the adapter, because they never passed through the BF16 cast.

![Directional projection across the seven GGUFs, and a four-way causal control.](/assets/posts/bf16-lora-merge-underflow/survival.png)

The natural objection is Q4_K noise. On the Q4_K tensors inside `Q4_K_M`, `||W_gguf − W||_F` is 84× to 117× `||ΔW||_F`. That error is large. It is also nearly zero-mean and nearly orthogonal to `ΔW`.

A four-way control separates the two effects. Quantize the untouched base: BaseOnly is near zero on most tensors. Quantize the FP32 merge: the projection stays at 0.98–1.02 on the Q6_K controls, and near 1 on Q4_K. Quantize the BF16 merge: the projection falls to 0.55–0.67. Shipped `Q4_K_M` sits at 0.50–0.67 on the same tensors. Q4_K noise is loud. The BF16 cast is what removes the coherent signal.

This is a weight-space audit, not an end-to-end coding benchmark. Survival of `ΔW` in the stored tensors is not pass@k. It is the thing a merge is supposed to write down.

## Three fixes

1. Quantize from the FP32 merged weights. Do not round to BF16 first.
2. If you store a dense merge, use F16 when `max(|W|)` is safely below 65,504.
3. If the file must be BF16, round stochastically.

The failure mode is old. [huggingface/peft#1388](https://github.com/huggingface/peft/issues/1388) already noted that `merge_and_unload()` on BF16 weights changes the parameters. [AI-Hypercomputer/maxdiffusion#513](https://github.com/AI-Hypercomputer/maxdiffusion/pull/513) (October 2026) measured about half a LoRA delta lost to BF16 round-to-nearest. [unslothai/unsloth#21931](https://github.com/unslothai/unsloth/issues/21931) (7 December 2026) added opt-in stochastic rounding for the same reason.

`banyohavlusu23` published the raw `adapter_bf16.safetensors` and `merge_fable.py`. Without those two files this audit would have been a guess. The useful report is the trap in the default cast.

## Reproducibility

The measurements use HTTP range requests against the public GGUF files and the base shards, so a tensor can be checked without downloading every quant. The same adapter, the same base revision, and the same projection recover the numbers above. The CLI is `lora-merge-audit`. GitHub URL to be added once the repository is published.
