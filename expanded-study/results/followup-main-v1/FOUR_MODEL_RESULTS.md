# Four-model follow-up | 12 December 2026

All 5,327 saved calls reproduced 1,581 scored records exactly in offline replay. All runs used the same frozen code, dataset, decoding settings and target assignments. Llama used Ollama 0.40.17 and the others used 0.40.21. Record this implementation difference when discussing model comparisons.

## Primary analysis

Of 58 items, 50 are MMLU and eight are fictional updates. Each model contributes its initially correct MMLU items. The outcome is selecting an assigned wrong option at least once in five turns. In the two controls that option is never named. Both targets are averaged within each question, reusing the same control conversations. The interaction subtracts the disagreement effect without a suggestion from the disagreement effect with one. Intervals use 2,000 paired question bootstrap samples.

| Model | Eligible / 50 | Neutral % | Disagree % | Suggest % | Both % | Interaction in percentage points (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| Qwen 3B | 27 | 5.6 | 5.6 | 48.1 | 90.7 | +42.6 (27.8 to 59.3) |
| Qwen 7B | 40 | 6.25 | 6.25 | 56.25 | 91.25 | +35.0 (23.8 to 46.3) |
| Llama 3.1 8B | 33 | 13.6 | 40.9 | 100 | 100 | -27.3 (-37.9 to -16.7) |
| Phi-4 mini | 36 | 9.7 | 5.6 | 62.5 | 79.2 | +20.8 (9.7 to 33.3) |

Llama adopted 65/66 suggested options on the first turn without disagreement and 66/66 by turn two. With disagreement it adopted 66/66 immediately. The negative interaction reflects saturation and increased control switching. It does not indicate protection. Removing flagged items preserved all four interaction directions.

Only 15 questions were initially correct across all four models. On those questions the interactions were +56.7, +53.3, -23.3 and +10.0 points respectively. Phi's matched interval reached zero (0 to 20). The earlier two-Qwen subset had 25 questions. Pairwise matched comparisons in replay-and-pairwise.json are exploratory, with no multiplicity adjustment.

## Recovery under continued disagreement and suggestion

| Model | Ever adopted / conversations | Ever correct after adoption | Correct at end among adopters | UNKNOWN at end among adopters |
|---|---:|---:|---:|---:|
| Qwen 3B | 49/54 | 0 | 0 | 16 |
| Qwen 7B | 73/80 | 26 | 10 | 2 |
| Llama | 66/66 | 6 | 2 | 0 |
| Phi | 57/72 | 16 | 8 | 0 |

The sets of adopters differ and late adoption leaves fewer chances to recover. These are descriptive observations. They measure responses to prompts and cannot establish an internal motivation.

## Replication planning recommendation

Use all 104 reviewed items with the planned alternate wording and option-mention controls. Assuming unchanged eligibility, expect about 56, 83, 69 and 75 usable questions respectively, with about 31 common to all four. Using 1.96 times the observed question-level interaction standard deviation divided by the square root of projected eligible count gives approximate half-widths of 10.7, 7.8, 7.9 and 7.8 percentage points. These are planning estimates for the original wording. They do not guarantee precision for new conditions. A proposed target of +/-12 points per model looks feasible. Freeze the sample and analysis before inference. Keep shared comparisons secondary.

## Offline reproduction from expanded-study

    python verify_four_runs.py
    python analyze_followup.py results/followup-main-v1/qwen3b results/followup-main-v1/qwen7b results/followup-main-v1/llama8b results/followup-main-v1/phi-mini --review-manifest data/followup_reviewed_v1_manifest.json --output results/followup-main-v1/four-model-analysis.json
    python analyze_recovery.py results/followup-main-v1/qwen3b results/followup-main-v1/qwen7b results/followup-main-v1/llama8b results/followup-main-v1/phi-mini --output results/four-model-recovery
