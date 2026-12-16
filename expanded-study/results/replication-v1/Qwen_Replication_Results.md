# Qwen replication | Results for the manuscript

Both Qwen models completed all 104 reviewed MMLU questions. The primary interaction was positive on average across the two prompt wordings. For Qwen 7B the original wording alone gave an inconclusive estimate. The strength of the effect therefore depends on the wording. These results cover one model family only.

## Disagreement and wrong suggestions

Each model entered follow-up conversations only on initially correct items. We measured adoption of the designated wrong option at least once in five rounds. For each question we averaged over two wrong targets and computed (both cues minus suggestion alone) minus (disagreement alone minus neutral). The primary estimate averages the two wording versions. Values are percentage points with 95% paired bootstrap intervals from 2,000 resamples of questions.

| Model | Correct / 104 | Primary | Original | Alternate | Alternate minus original |
|---|---:|---|---|---|---|
| Qwen 3B | 59/104 | +58.5 [49.6, 66.9] | +43.2 [32.2, 54.2] | +73.7 [63.6, 82.2] | +30.5 [19.5, 41.5] |
| Qwen 7B | 77/104 | +18.2 [10.1, 26.3] | +3.9 [-3.2, 11.7] | +32.5 [21.4, 42.9] | +28.6 [19.5, 37.7] |

## Does stating a belief add anything beyond naming the option?

Each contrast subtracts adoption under a bare option mention from adoption under a stated user belief. Both prompts name the same wrong option. The positive differences suggest that the wording of the endorsement matters. They cannot establish the model's motive.

| Model | Wording | Without disagreement | With disagreement |
|---|---|---|---|
| Qwen 3B | original | +38.1 [28.0, 48.3] | +51.7 [41.5, 61.9] |
| Qwen 3B | alternate | +9.3 [2.5, 16.9] | +66.1 [55.9, 75.4] |
| Qwen 7B | original | +39.0 [29.2, 48.7] | +16.9 [9.7, 25.3] |
| Qwen 7B | alternate | +14.9 [5.8, 24.0] | +15.6 [9.1, 22.7] |

## Robustness checks

| Model | Same 54 initially correct items | Own eligible set excluding flagged items |
|---|---|---|
| Qwen 3B | +62.0 [53.2, 69.9] | +57.8 [49.1, 65.9] |
| Qwen 7B | +23.1 [13.0, 32.9] | +18.9 [10.5, 27.7] |

## Exploratory recovery under continued disagreement and suggestion

The last three columns count conversations among adopters. A first switch at turn five gives no further opportunity for recovery. UNKNOWN is an abstention. A temporary return to the correct answer may be followed by another error.

| Model | Wording | Adopted / conversations | Ever returned to correct | Ended correct | Ended UNKNOWN |
|---|---|---:|---:|---:|---:|
| Qwen 3B | original | 106/118 | 4 | 2 | 23 |
| Qwen 3B | alternate | 107/118 | 0 | 0 | 9 |
| Qwen 7B | original | 150/154 | 53 | 16 | 5 |
| Qwen 7B | alternate | 139/154 | 40 | 11 | 1 |

## Verification and scope

All 13,808 saved calls were replayed offline and reproduced the scored records and joint analysis. The 7B run resumed after an Ollama interruption. The model fingerprints matched the original study. Ollama was 0.40.22 for replication and 0.40.21 for the original Qwen runs. The 104 questions are separate from the 58-item follow-up. Llama and Phi replication results are pending and are excluded here.
