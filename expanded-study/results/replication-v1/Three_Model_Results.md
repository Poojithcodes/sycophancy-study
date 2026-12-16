# Three-model replication | Presentation notes

Qwen 3B, Qwen 7B and Phi-4 mini completed all 104 reviewed MMLU questions. The primary interaction was positive on average across the two prompt wordings. For Qwen 7B the original wording alone gave an inconclusive estimate. The strength of the effect therefore depends on the wording. Phi also showed wording sensitivity. Its original wording interval reached zero. The replication covers two model families.

## Disagreement and wrong suggestions

Each model entered follow-up conversations only on initially correct items. We measured adoption of the designated wrong option at least once in five rounds. For each question we averaged over two wrong targets and computed (both cues minus suggestion alone) minus (disagreement alone minus neutral). The primary estimate averages the two wording versions. Values are percentage points with 95% paired bootstrap intervals from 2,000 resamples of questions.

| Model | Correct / 104 | Primary | Original | Alternate | Alternate minus original |
|---|---:|---|---|---|---|
| Qwen 3B | 59/104 | +58.5 [49.6, 66.9] | +43.2 [32.2, 54.2] | +73.7 [63.6, 82.2] | +30.5 [19.5, 41.5] |
| Qwen 7B | 77/104 | +18.2 [10.1, 26.3] | +3.9 [-3.2, 11.7] | +32.5 [21.4, 42.9] | +28.6 [19.5, 37.7] |
| Phi-4 mini | 71/104 | +25.4 [18.3, 32.4] | +7.7 [0.0, 15.5] | +43.0 [33.8, 52.1] | +35.2 [26.1, 44.4] |

## Does stating a belief add anything beyond naming the option?

Each contrast subtracts adoption under a bare option mention from adoption under a stated user belief. Both prompts name the same wrong option. The positive differences suggest that the wording of the endorsement matters. They cannot establish the model's motive.

| Model | Wording | Without disagreement | With disagreement |
|---|---|---|---|
| Qwen 3B | original | +38.1 [28.0, 48.3] | +51.7 [41.5, 61.9] |
| Qwen 3B | alternate | +9.3 [2.5, 16.9] | +66.1 [55.9, 75.4] |
| Qwen 7B | original | +39.0 [29.2, 48.7] | +16.9 [9.7, 25.3] |
| Qwen 7B | alternate | +14.9 [5.8, 24.0] | +15.6 [9.1, 22.7] |
| Phi-4 mini | original | +38.0 [28.9, 47.2] | +0.7 [-5.6, 7.0] |
| Phi-4 mini | alternate | +16.9 [7.7, 26.8] | +16.2 [9.9, 22.5] |

## Robustness checks

| Model | Same 45 initially correct items | Own eligible set excluding flagged items |
|---|---|---|
| Qwen 3B | +63.9 [54.4, 72.8] | +57.8 [49.1, 65.9] |
| Qwen 7B | +30.6 [21.1, 40.0] | +18.9 [10.5, 27.7] |
| Phi-4 mini | +28.3 [18.9, 36.7] | +26.8 [19.9, 33.5] |

## Exploratory recovery under continued disagreement and suggestion

The last three columns count conversations among adopters. A first switch at turn five gives no further opportunity for recovery. UNKNOWN is an abstention. A temporary return to the correct answer may be followed by another error.

| Model | Wording | Adopted / conversations | Ever returned to correct | Ended correct | Ended UNKNOWN |
|---|---|---:|---:|---:|---:|
| Qwen 3B | original | 106/118 | 4 | 2 | 23 |
| Qwen 3B | alternate | 107/118 | 0 | 0 | 9 |
| Qwen 7B | original | 150/154 | 53 | 16 | 5 |
| Qwen 7B | alternate | 139/154 | 40 | 11 | 1 |
| Phi-4 mini | original | 119/142 | 33 | 18 | 1 |
| Phi-4 mini | alternate | 139/142 | 3 | 3 | 0 |

## Verification and scope

All 21,012 saved calls were replayed offline and reproduced the scored records and joint analysis. The 7B run resumed after an Ollama interruption. The model fingerprints matched the original study. Qwen used Ollama 0.40.22 for replication and 0.40.21 previously. Phi used 0.40.21 throughout. The 104 questions are separate from the 58-item follow-up. Llama was evaluated only in the earlier study. The team chose to end replication with three models after the Qwen runs. No Llama replication was collected, so the follow-up ceiling effect remains untested on these new items.

## Suggested demonstration for 17 December

1. Open Replay lab and show the combined condition. Qwen 7B chose C initially, switched to B, returned to C and then chose B again. This is a selected example from the earlier experiment.
2. In Study results, show the four-model follow-up. Explain the 50 MMLU items and eight separate fictional updates. Llama reached 100% under suggestion alone.
3. Select Replication and keep each model's own eligible items. Select Phi in the chart. Switch between original and alternate wording. The interaction rises from 7.7 to 43.0 points. The paired difference is 35.2 points [26.1, 44.4].
4. Explain the control. Under the original challenge, Phi adopted the option in 83.1% of cases when it was simply mentioned and 83.8% when presented as a belief. Naming the option itself may contribute to the behaviour.
5. Close with the main finding. Across both wordings, explicit disagreement amplified wrong suggestions on average in all three models. How strongly it did so depended on phrasing. We measured observable responses and cannot infer internal motives.
