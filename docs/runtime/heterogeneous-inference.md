# Long-context inference on a V100 and an RTX 3060

For Qwen3.8-27B-UD-Q6_K on two GPUs sharing a Thunderbolt link, distributing layers reduced the time to read a long input. Generating each subsequent token took longer across the two cards. The overall result depended on the number of input tokens, the output length and how much of the prefix was already cached.

## Cold requests near 131K

A used a Tesla V100 32 GB. B used the same V100 plus an RTX 3060 12 GB with a 3:1 layer split. Each request started in a fresh server process, with Q8_0 K/V, Flash Attention, one slot and 128 generated tokens. Both configurations kept the model weights in VRAM. Each cell gives the median of two observations. The order of the two server configurations was reversed on the second pass.

| Speculation | Input tokens | Prefill A / B (tokens/s) | Decode A / B (tokens/s) | Full request A / B (s) | Energy of both boards A / B (kJ) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off | 130,943 | 291.96 / 371.98 | 12.98 / 11.36 | 458.34 / 363.25 | 82.93 / 96.99 |
| DFlash2 | 130,935 | 291.91 / 359.64 | 42.57 / 32.60 | 451.59 / 368.02 | 81.75 / 96.14 |

Both rows used a 131,072-position context. DFlash2 required additional headroom. It used a later server build with a scheduler fix, so comparisons between rows change two factors. Across all four input lengths the placements produced identical output token IDs in 8 of 8 pairs with speculation off and 6 of 8 pairs with DFlash2. The paired CSV includes all 32 requests, grouped into 16 pairs. Throughput measures the server phases, wall time covers the HTTP request, and energy includes the RTX even in A. [Download the paired measurements](data/long-context-pairs.csv).

## Prefix reuse changes the workload

A separate F16 KV experiment compared two histories, prefixes of 768 and 2,560 tokens, and new inputs of 64 and 384 tokens. After a warm first turn the server reused 764 or 2,556 positions. The V100 alone completed the continuation sooner in all 16 comparisons. A second experiment inserted a background request between the first turn and its continuation. With one slot it evicted the prefix. With two slots the continuation retained 2,556 cached positions and its median time fell from 9.84 to 3.99 seconds over four pairs. The server reserved 8,192 positions per slot. [Prefix measurements](data/reuse-pairs.csv) and [slot measurements](data/slots-pairs.csv).

For a new deployment, record cold and warm turns separately, including the actual cache-hit count, slot routing and generated-token count. An advertised context limit or an accepted HTTP request alone cannot establish that the prompt prefix was reused.
