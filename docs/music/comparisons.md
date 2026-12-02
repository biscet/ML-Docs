# Building a training set for music search

Suppose a drummer plays the same groove on two kits. One recording is a good match for the other when the listener asks for the same rhythm. A different groove on the original kit can be a better match for the sound of the drums. SBS-Music-Training, assembled by Oboro, records which question each example answers.

## What counts as a match?

A row in `triplets.jsonl` has an `anchor` (the query), a `positive`, a `negative`, and an `axis`. For `drum_rhythm`, the positive can repeat the MIDI performance on a different kit. The negative can keep the kit and change the performance. For `drum_timbre` the roles reverse. For `genre`, the label comes from catalog metadata. The `source` and `evidence` fields tell you how to interpret the choice. The drum examples use recordings from Google's [Expanded Groove MIDI Dataset](https://magenta.withgoogle.com/datasets/e-gmd).

The core collection has 14,359 audio items and 24,037 triplets across ten axes. Three files are enough to inspect the data for a MERT experiment. `items.jsonl` maps IDs to clips and splits. `triplets.jsonl` contains the comparisons. `encoder_bank/mert_mixed.npz` holds one vector per clip. The full catalog in `library.jsonl` also includes material for tasks such as search within a track.

Run this from the dataset directory to inspect one actual training example.

```python
import json
from pathlib import Path

with Path("items.jsonl").open(encoding="utf-8") as stream:
    clips = {row["id"]: row for row in map(json.loads, stream)}
with Path("triplets.jsonl").open(encoding="utf-8") as stream:
    row = next(r for r in map(json.loads, stream)
               if r["split"] == "train" and r["axis"] == "drum_rhythm")
for role in ("anchor", "positive", "negative"):
    clip = clips[row[role]]
    assert clip["split"] == row["split"]
    print(role, clip["path"])
```

## Keep related recordings together

Use the `split` already assigned to each row. A random split of triplets can put two renders of one performance on opposite sides of the evaluation. SBS groups E-GMD kit variants by performance and MTC melody variants by related tune family. In FMA it groups by artist and album. VocalSet is held out to check whether a melody metric fitted on rendered tunes transfers to singing. E-GMD drummers and kit presets can still recur across splits.

`profiles/text_pairs.jsonl` tests whether a text query retrieves its recording. Its `kind` distinguishes listener tags, captions derived from synthesis parameters, and free descriptions. For an experiment that fits on free descriptions, use `profiles/caption_adaptation/text_pairs.jsonl` throughout. Of its 506 descriptions, 125 are for training, 36 for validation, and 345 for testing. The full text test in the main split overlaps this adaptation set.

Once the split and the axis are fixed, use the same examples to compare uniform and learned weights. [Fit and test the retrieval metric](retrieval-training.md).
