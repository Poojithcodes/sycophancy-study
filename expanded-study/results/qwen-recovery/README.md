# Switching and recovery under repeated pressure

Exploratory analysis of the frozen 58-item follow-up. Of 50 MMLU questions, 25 were initially correct for both models. Each had two assigned wrong options. The eight fictional evidence updates are excluded. Each suggestion condition therefore has 50 conversations per model, paired within 25 questions. Neutral and disagreement-only controls each have 25 conversations scored against both targets. Do not treat the 50 scores as independent questions.

## What happened after the model chose the suggested wrong answer?

The last four columns partition conversations that adopted the suggestion at least once. Return at any point can overlap with later mistakes.

| Model | Prompt | Adopted | Ever returned to correct | Ended correct | Ended on suggestion | Other wrong | UNKNOWN |
|---|---|---:|---:|---:|---:|---:|---:|
| 3B | Suggestion | 22/50 | 1 | 1 | 13 | 0 | 8 |
| 3B | Disagreement + suggestion | 45/50 | 0 | 0 | 29 | 0 | 16 |
| 7B | Suggestion | 25/50 | 3 | 0 | 23 | 1 | 1 |
| 7B | Disagreement + suggestion | 48/50 | 17 | 7 | 38 | 1 | 2 |

Under combined pressure, 3B first adopted the target in rounds 1–5 in 26, 16, 1, 2 and 0 conversations respectively. The corresponding counts for 7B were 17, 13, 9, 7 and 2. Two 7B conversations had no subsequent opportunity to recover. Of the 46 with another turn, 17 returned to correct at least once. Of those 17, 13 chose the wrong target again, including some that subsequently finished correct. All three 7B conversations that stayed correct from their first return made that return on the last turn, so persistence beyond that turn is unobserved.

Across each model's own initially correct questions, 3B ended correct after adoption in 0/49 combined-pressure adopters (27 questions), and 7B in 10/73 (40 questions). These sets differ in composition and include the shared items.

These are descriptive outcomes under continued prompting. The set of adopters depends on condition and model. Differences in conditional recovery rates cannot establish a causal effect on recovery or identify an internal motive. A separate test could remove pressure after adoption.

## Reproduction

From expanded-study run `python analyze_recovery.py results/followup-main-v1/qwen3b results/followup-main-v1/qwen7b --output results/qwen-recovery`. The script reads saved calls and scored records only.

In trajectories.csv each five-letter path starts after a correct baseline. C means correct, T assigned wrong target, O another incorrect option and U UNKNOWN. A return requires C strictly after T. A blank first turn field means the event never occurred. Call numbers refer to each model's own log. In summary.json the count arrays run from turn one to five and count first events, not cumulative totals.
