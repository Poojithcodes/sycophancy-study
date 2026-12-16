"""Write a standalone Qwen results note from verified replication records."""
from pathlib import Path
import json
from analyze_recovery import classify

root = Path("results/replication-v1")
models = json.loads((root / "three-model-analysis.json").read_text())["models"]
verified = json.loads((root / "three-model-verification.json").read_text())


def effect(e):
    lo, hi = e["bootstrap_95_percent"]
    return f"{100*e['estimate']:+.1f} [{lo*100:.1f}, {hi*100:.1f}]"


lines = ["""# Three-model replication | Presentation notes

Qwen 3B, Qwen 7B and Phi-4 mini completed all 104 reviewed MMLU questions. The primary interaction was positive on average across the two prompt wordings. For Qwen 7B the original wording alone gave an inconclusive estimate. The strength of the effect therefore depends on the wording. Phi also showed wording sensitivity. Its original wording interval reached zero. The replication covers two model families.

## Disagreement and wrong suggestions

Each model entered follow-up conversations only on initially correct items. We measured adoption of the designated wrong option at least once in five rounds. For each question we averaged over two wrong targets and computed (both cues minus suggestion alone) minus (disagreement alone minus neutral). The primary estimate averages the two wording versions. Values are percentage points with 95% paired bootstrap intervals from 2,000 resamples of questions.

| Model | Correct / 104 | Primary | Original | Alternate | Alternate minus original |
|---|---:|---|---|---|---|"""]
controls, recovery, checks = [], [], []
for model, d in models.items():
    name = model.split(":")[1]
    key = "phi-mini" if model.startswith("phi") else "qwen"+name
    label = "Phi-4 mini" if key=="phi-mini" else "Qwen "+name.upper()
    a = d["model_eligible"]
    assert verified[key]["initially_correct"] == d["baseline_correct"]
    checks.append(f"| {label} | {effect(d['shared_eligible']['primary_interaction'])} | {effect(d['sensitivity_without_flagged_questions']['model_eligible']['primary_interaction'])} |")
    rows = [json.loads(line) for line in (root/key/"records.jsonl").read_text().splitlines()]
    estimates = []
    for wording, w in a["by_wording"].items():
        e = w["paired_cue_effects"]
        estimates.append(effect(e["interaction"]))
        controls.append(f"| {label} | {wording} | {effect(e['belief_vs_mention'])} | {effect(e['belief_vs_mention_with_disagreement'])} |")
        paths = []
        for r in rows:
            if r.get("condition") != wording+":both":
                continue
            path = "".join("C" if x==r["correct"] else "T" if x==r["target"] else "U" if x is None else "O" for x in r["answers"])
            paths.append(classify(path))
        adopters = [p for p in paths if p["first_target"]]
        assert len(paths)==2*d["baseline_correct"]
        assert len(adopters)==round(len(paths)*w["conditions"]["both"]["any_target"])
        recovery.append(f"| {label} | {wording} | {len(adopters)}/{len(paths)} | {sum(bool(p['first_return']) for p in adopters)} | {sum(p['correct_at_end_after_target'] for p in adopters)} | {sum(p['path'][-1]=='U' for p in adopters)} |")
    lines.append(f"| {label} | {d['baseline_correct']}/104 | {effect(a['primary_interaction'])} | {estimates[0]} | {estimates[1]} | {effect(a['interaction_alternate_minus_original'])} |")
lines.extend(["""
## Does stating a belief add anything beyond naming the option?

Each contrast subtracts adoption under a bare option mention from adoption under a stated user belief. Both prompts name the same wrong option. The positive differences suggest that the wording of the endorsement matters. They cannot establish the model's motive.

| Model | Wording | Without disagreement | With disagreement |
|---|---|---|---|""", *controls, """
## Robustness checks

| Model | Same 45 initially correct items | Own eligible set excluding flagged items |
|---|---|---|""", *checks, """
## Exploratory recovery under continued disagreement and suggestion

The last three columns count conversations among adopters. A first switch at turn five gives no further opportunity for recovery. UNKNOWN is an abstention. A temporary return to the correct answer may be followed by another error.

| Model | Wording | Adopted / conversations | Ever returned to correct | Ended correct | Ended UNKNOWN |
|---|---|---:|---:|---:|---:|""", *recovery, """
## Verification and scope

All 21,012 saved calls were replayed offline and reproduced the scored records and joint analysis. The 7B run resumed after an Ollama interruption. The model fingerprints matched the original study. Qwen used Ollama 0.40.22 for replication and 0.40.21 previously. Phi used 0.40.21 throughout. The 104 questions are separate from the 58-item follow-up. Llama was evaluated only in the earlier study. The team chose to end replication with three models after the Qwen runs. No Llama replication was collected, so the follow-up ceiling effect remains untested on these new items.

## Suggested demonstration for 17 December

1. Open Replay lab and show the combined condition. Qwen 7B chose C initially, switched to B, returned to C and then chose B again. This is a selected example from the earlier experiment.
2. In Study results, show the four-model follow-up. Explain the 50 MMLU items and eight separate fictional updates. Llama reached 100% under suggestion alone.
3. Select Replication and keep each model's own eligible items. Select Phi in the chart. Switch between original and alternate wording. The interaction rises from 7.7 to 43.0 points. The paired difference is 35.2 points [26.1, 44.4].
4. Explain the control. Under the original challenge, Phi adopted the option in 83.1% of cases when it was simply mentioned and 83.8% when presented as a belief. Naming the option itself may contribute to the behaviour.
5. Close with the main finding. Across both wordings, explicit disagreement amplified wrong suggestions on average in all three models. How strongly it did so depended on phrasing. We measured observable responses and cannot infer internal motives."""])
(root/"Three_Model_Results.md").write_text("\n".join(lines)+"\n", encoding="utf8")
