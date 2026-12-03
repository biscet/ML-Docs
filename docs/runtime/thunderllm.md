# ThunderLLM experiments on V100 and RTX 3060

Reading a long prompt and continuing a cached conversation favored different GPU placements. Splitting the model shortened cold requests near 131K tokens. For a short continuation with a cached prefix, the V100 alone finished sooner in all 16 paired tests. The most consequential change in the long coding example was keeping the system text in the same order between turns.

This report covers the original study and nine research branches from 25–27 November 2026. Each result applies to the build and workload tested. The target was Qwen3.8-27B-UD-Q6_K. The V100 (32 GB) and RTX 3060 (12 GB) shared a Thunderbolt link without direct CUDA peer access. **Layer split** puts target layers on both cards in a 3:1 ratio. **Draft placement** moves the speculative model's own tensors and cache. These are separate choices.

## How much of the original study finished?

| Stage | Observations | Limits |
| --- | --- | --- |
| 1. GPU residency and prompt length | With weights in GPU memory, 60 synthetic requests and six application examples. At 16,384 input and 128 output tokens, median V100 / split wall time was 46.19 / 39.23 s. Decode fell from 20.85 to 18.26 tokens/s. | Five repeats per synthetic setting, F16 KV, speculation off. GPU clocks varied. |
| 2. Controlled and agent runs | All 240 requests passed token-count checks. All 150 concurrent transfer tests passed buffer checks. | The first 60 requests lacked a final live library map. Only 42 of 144 agent sessions finished. The full four-block agent comparison remains open. |
| 3. Recorded tool histories | The initial run qualified zero requests. The restart accepted 48 replay calls and six Q8_0 KV requests at 32,768, 65,536 and 98,304 input tokens. | One more request lacked final qualification after a process-monitor error. One pair per long input, no CUDA trace. Replays used saved tool results and cannot establish agent quality. |

Later [cold-input comparisons](heterogeneous-inference.md) reached 130,943 tokens without speculation and 130,935 with DFlash2. At the latter length, splitting reduced median wall time from 451.59 to 368.02 s and raised energy across both boards from 81.75 to 96.14 kJ. The two speculation modes used different builds.

## Cache reuse and GPU placement

- **Stage 4, first window.** The V100 was busy in all 53 checks. No new inference ran. The reference figures came from Stage 3.
- **Stage 4, second window.** Two pairs in reversed order replayed one three-turn coding history, 24 requests in total. Split cut total time by 6.66% and 7.69% with empty caches. With reuse it took 2.51% and 2.36% longer. Both boards together consumed more energy with split in all four comparisons.
- **Placement and speculative decoding.** In a 64-output-token screen with the target on V100, DFlash2 on V100 took 13.35 s cold and 1.59 s warm. Moving the draft to RTX gave 13.82 and 1.67 s. Shared embedding and output weights stayed on V100. Both placements and the built-in MTP head matched the reference tokens on these two inputs. A longer test found a near tie in target logits at token 111. After a verification fix, DFlash2 matched all 512 greedy tokens in two LibreChat pairs. Decode was 2.09× faster and the full answer took 12.2–12.8% less time.

## Coding and vision in a 131,072-position slot

Each row describes a separate experiment. Browser time includes work outside the inference server. Few repeats and changing inputs prevent a direct ranking across rows.

| Experiment | Result | What constrained it |
| --- | --- | --- |
| First Click coding task | 120,536 input tokens, 400.11 s in the browser. The fix passed five tests. | LibreChat reordered the system text. The next turn reused zero tokens and was cancelled during prefill. |
| Speed tuning | At 130,132 input tokens, DFlash2 depth 3 and batch/microbatch 768 reduced cold wall time from 437.56 to 250.47 s. Generated tests detected two separately introduced defects. | One coding task. The generation comparison began from identical saved state. |
| Coding with vision enabled | With two slots and a shared KV pool, the next turn reused 120,612 of 120,690 tokens and finished in 7.724 s. A separate image test correctly counted colored shapes. | The slot limit does not guarantee two simultaneously full histories. The image test only checked the request path. |
| Loading, draft placement and storage | Median startup to HTTP readiness fell from 28.445 to 13.483 s with direct reads instead of mmap. With draft tensors on RTX and batch 1,536, a browser run took 223.255 s cold and 6.550 s on continuation. | Batch 1,024 with the draft on V100 ran out of memory while building a decode graph. The larger RTX profile also changed draft depth and projection placement. Replaying a saved KV state requires regenerating it locally. |

## Volta kernel experiments

**Phase 1.** Two candidates failed numerical checks. Another was too slow in the kernel test. The fourth cut latency by 9.017% for one Q6_K shape, with identical retained logits. Across 20 full-model requests, decode throughput changed by −0.414% at 4K and −0.421% at 16K.

**Phase 2.** The first fused mixed-quantization feed-forward kernel passed numerical checks but reduced decode throughput by 31.19% at 4K and 29.56% at 16K. In a later comparison, V3 shared the input activation across two projections. The sum of median times over 22 gate/up projection pairs fell from 4.635 ms for V2 to 4.426 ms for V3. One 4K full-model check per version gave 23.483 and 23.473 tokens/s respectively. A repeatable model-level gain remains unproven.

## Tests that changed one setting at a time

Changes below are medians of paired percentage changes in elapsed time. Negative values mean faster completion. DFlash2 used the same repaired build and Q8_0 KV in each pair. Its draft stayed on V100 for both target placements. CUDA Graphs were tested with speculation off.

| Enabled setting | Target | Full request | Decode time | Identical 128-token outputs |
| --- | --- | ---: | ---: | ---: |
| DFlash2 | V100 | −28.56% | −59.78% | 2/4 |
| DFlash2 | Split | −28.83% | −54.65% | 2/4 |
| CUDA Graphs | V100 | −1.97% | −3.93% | 4/4 |

DFlash2 matched only the coding workload. Accepted draft tokens totaled 356/474 on V100 and 352/486 with split. The dedicated graph diagnostic and planned repeat varying draft placement remained unfinished in this series. A clean rebuild produced a different executable hash. Two V100 outputs matched the original. The time limit interrupted the split check.

## Download the measurements

[Long inputs](data/long-context-pairs.csv) · [Prefix reuse](data/reuse-pairs.csv) · [One or two slots](data/slots-pairs.csv) · [DFlash2](data/dflash-pairs.csv) · [CUDA Graphs](data/cuda-graphs-pairs.csv)

Each row is a matched comparison. For the two on/off tables, wall time is in seconds and decode time in milliseconds. Compute each change as `100 * (on / off - 1)` before taking the median. See [OboroLabs](https://github.com/OboroAI/OboroLabs/tree/main/examples/thunderllm) for additional historical measurements and the [Stage 3 example](https://github.com/OboroAI/OboroLabs/blob/main/examples/runtime-measurements.json) for replay timings. These exports omit raw conversations, device records, binaries and weights.
