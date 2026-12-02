# Training and testing a music retrieval metric

To find tracks with a similar kick pattern, start with the audio vectors in SBS-Music-Training. The encoder has already processed each clip. Model Improvement Lab learns how much each coordinate should count when comparing two vectors. A separate set of weights can learn what matters for genre, melody or drum timbre. [How the comparisons are labeled](comparisons.md).

## Choose a profile

| Profile | Input to the experiment |
| --- | --- |
| `mert`, `mert-mixed` | 768 coordinates from MERT. `mert` uses the last layer. `mert-mixed` averages layers 6, 9 and 12. |
| `clap`, `music-clap` | 512 audio coordinates from CLAP HTSAT unfused or larger CLAP Music. Each encoder has its own vector bank. |
| `muq` | 512 MuQ-MuLan coordinates. The `melody` experiment uses field recordings from the Meertens collection. |
| `hybrid` | Separate CLAP and MERT ranks for the same candidates. The trained parameter controls each ranking's contribution. |

For an audio profile, normalize each vector to unit length and compute the distance $D(a,b)=\sum_i w_i(a_i-b_i)^2$. Uniform weights give the same order as cosine similarity. On `train`, fit nonnegative weights that sum to the vector dimension. The goal is to put the positive closer to the query than the negative. A logistic loss penalizes wrong ordering, and regularization pulls the weights toward one. On `validation`, compare the baseline and four regularization strengths. A tie favors the baseline, then the stronger regularization.

Hybrid uses reciprocal rank fusion. Each encoder contributes a term proportional to $1/(20+r)$, where $r$ is a candidate's rank within the supplied list. Only the relative order of the two labeled candidates is known. Fit the CLAP share on training lists, select from the shortlist and the equal mix on validation, then score the fixed mix on test lists.

## Reproduce the kick-pattern experiment

Use Python 3.11 or later and a local SBS dataset directory containing `items.jsonl`, `triplets.jsonl`, the bank `encoder_bank/mert_mixed.npz`, and the encoder card `profiles/mert-mixed.json`. From the parent of the two cloned repositories, run the following in a Python environment. The optional `music` dependencies install NumPy. [Training code](https://github.com/biscet/Model-Improvement-Lab) · [Evaluation code](https://github.com/OboroAI/OboroLabs)

```bash
export SBS=/path/to/SBS-Music-Training/dataset
python3 -m pip install './OboroLabs[music]'
python3 Model-Improvement-Lab/coach.py music train \
  --dataset "$SBS" --profile mert-mixed --axis kick_pattern --output kick.json
oborolabs music-test "$SBS" --profile mert-mixed --axis kick_pattern --weights kick.json
```

For a first run with synthetic vectors, create a small dataset with `python3 Model-Improvement-Lab/examples/music_fixture.py /tmp/music-example`. Use `/tmp/music-example` as `SBS`, `custom` as the profile and `melody` as the axis in both commands. Pick a fresh output filename for each run. [Synthetic example script](https://github.com/biscet/Model-Improvement-Lab/blob/main/examples/music_fixture.py)

The JSON stores the selected weights and input hashes. OboroLabs checks that the bank and manifests match before comparing learned and uniform weights on the same test examples. For a standard triplet, the closer candidate wins and a tie within $10^{-8}$ earns half a point. For listener judgments labeled `overall`, count each `comparison_id` once and compare all three possible pairs.

In the 2 December 2026 SBS reference run, `mert-mixed` trained on 336 kick-pattern triplets and selected weights on 66 validation triplets. The uniform metric picked the correct candidate on 7 of 54 test comparisons. The learned metric got 33 of 54. On a separate `overall` run, the same profile dropped from 6 of 11 listener judgments to 5 of 11. The counts come from `encoder_bank/facet_evaluation.json` in the dataset. Each core vector represents one central excerpt of up to five seconds. Testing search over whole tracks or arbitrary time selections requires scoring those windows separately.
