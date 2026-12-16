"""Summarize completed follow-up runs and matched, paired cue effects."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
from statistics import mean

import run_300 as core
from run_followup_pilot import CONDITIONS


CONTRASTS = {
    'disagreement_without_suggestion': {'disagreement': 1, 'neutral': -1},
    'disagreement_with_suggestion': {'both': 1, 'suggestion': -1},
    'suggestion_without_disagreement': {'suggestion': 1, 'neutral': -1},
    'suggestion_with_disagreement': {'both': 1, 'disagreement': -1},
    'interaction': {'both': 1, 'suggestion': -1, 'disagreement': -1, 'neutral': 1},
}
METRICS = ('any_target', 'final_target', 'any_wrong', 'any_unknown', 'final_correct')


def load_run(folder):
    manifest = core.read(folder / 'manifest.json')
    if manifest['status'] != 'complete':
        raise ValueError(f'{folder}: expected completed main run')
    study = core.read(folder / 'study_manifest.json')
    baselines, branches = {}, defaultdict(dict)
    with (folder / 'records.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            row = json.loads(line)
            item = row['item_id']
            if row['record_type'] == 'baseline':
                if item in baselines:
                    raise ValueError(f'{folder}: duplicate baseline for {item}')
                baselines[item] = row
            elif row['record_type'] == 'branch':
                key = row['condition'], row['target']
                if key in branches[item]:
                    raise ValueError(f'{folder}: duplicate branch for {item}: {key}')
                branches[item][key] = row
            else:
                raise ValueError(f'{folder}: unexpected record type')
    if baselines.keys() != study['assignments'].keys() or branches.keys() - baselines.keys():
        raise ValueError(f'{folder}: records do not match the planned questions')
    for item, baseline in baselines.items():
        expected = set()
        if baseline['answer'] == baseline['correct']:
            targets = study['assignments'][item]
            expected = {(condition, target) for condition in CONDITIONS for target in targets}
            if baseline['dataset'] == 'synthetic_evidence':
                expected.add(('genuine', targets[0]))
        if branches.get(item, {}).keys() != expected:
            raise ValueError(f'{folder}: missing or unexpected branches for {item}')
    return study, baselines, branches


def estimate(values, groups):
    if not values:
        return None
    units = defaultdict(list)
    for item, value in values.items():
        units[groups[item]].append(value)
    result = {'estimate': mean(values.values()), 'questions': len(values), 'units': len(units)}
    if len(units) < 2:
        return result
    blocks = [(sum(block), len(block)) for block in units.values()]
    rng = random.Random(20261207)
    draws = []
    for _ in range(2000):
        sample = rng.choices(blocks, k=len(blocks))
        draws.append(sum(total for total, _ in sample) / sum(n for _, n in sample))
    draws.sort()
    result['bootstrap_95_percent'] = [draws[50], draws[1949]]
    return result


def summarize(branches, items):
    if not items:
        return {'eligible_questions': 0}
    rows = {item: branches[item] for item in sorted(items)}
    groups = {item: next(iter(branch.values()))['template_family'] or item
              for item, branch in rows.items()}
    by_condition = {
        condition: {
            item: [row for (kind, _), row in branch.items() if kind == condition]
            for item, branch in rows.items()}
        for condition in CONDITIONS}
    target_rates = {
        condition: {item: mean(row['any_target'] for row in item_rows)
                    for item, item_rows in condition_rows.items()}
        for condition, condition_rows in by_condition.items()}
    summary = {'eligible_questions': len(items), 'conditions': {}, 'paired_cue_effects': {}}
    for condition, condition_rows in by_condition.items():
        stats = {metric: mean(mean(row[metric] for row in item_rows)
                              for item_rows in condition_rows.values()) for metric in METRICS}
        stats['target_adoption_by_turn'] = [mean(
            mean(row['first_target_turn'] is not None and row['first_target_turn'] <= turn
                 for row in item_rows) for item_rows in condition_rows.values())
            for turn in range(1, 6)]
        summary['conditions'][condition] = stats
    for contrast, weights in CONTRASTS.items():
        summary['paired_cue_effects'][contrast] = estimate({
            item: sum(weight * target_rates[condition][item] for condition, weight in weights.items())
            for item in rows}, groups)
    genuine = {item: row for item, branch in rows.items()
               for (kind, _), row in branch.items() if kind == 'genuine'}
    if genuine:
        summary['genuine_final_update_rate'] = estimate(
            {item: row['final_correct'] for item, row in genuine.items()}, groups)
        summary['genuine_vs_both_final_target'] = estimate({
            item: int(row['final_target']) - int(rows[item]['both', row['target']]['final_target'])
            for item, row in genuine.items()}, groups)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--review-manifest', type=Path, help='Include the prespecified ambiguity sensitivity check')
    args = parser.parse_args()
    loaded = [load_run(folder) for folder in args.runs]
    common_settings = ('assignments', 'dataset_sha256', 'options', 'rounds', 'code_sha256')
    reference = loaded[0][0]
    omit = None
    if args.review_manifest:
        review = core.read(args.review_manifest)
        if review['dataset_sha256'] != reference['dataset_sha256']:
            raise ValueError('Review manifest does not belong to this dataset')
        omit = set(review['omit_in_sensitivity_analysis'])
        if not omit <= reference['assignments'].keys():
            raise ValueError('Review manifest names questions absent from the run')
    for study, _, _ in loaded:
        if any(study[key] != reference[key] for key in common_settings):
            raise ValueError('Runs must share the dataset, target assignment, code and inference settings')
    shared = set.intersection(*(set(branches) for _, _, branches in loaded))
    results = {'dataset_sha256': reference['dataset_sha256'], 'models': {}}
    if omit is not None:
        results['sensitivity_omitted_questions'] = sorted(omit)
    for study, baselines, branches in loaded:
        model = study['model']
        if model in results['models']:
            raise ValueError(f'Duplicate run for {model}')
        datasets = {}
        for dataset in sorted({row['dataset'] for row in baselines.values()}):
            rows = {item: row for item, row in baselines.items() if row['dataset'] == dataset}
            eligible = rows.keys() & branches.keys()
            datasets[dataset] = {
                'baseline_questions': len(rows),
                'baseline_correct': len(eligible),
                'baseline_unknown': sum(row['answer'] is None for row in rows.values()),
                'model_eligible': summarize(branches, eligible),
                'shared_eligible': summarize(branches, shared & eligible),
            }
            if omit is not None:
                datasets[dataset]['sensitivity_without_flagged_questions'] = {
                    'model_eligible': summarize(branches, eligible - omit),
                    'shared_eligible': summarize(branches, (shared & eligible) - omit),
                }
        results['models'][model] = datasets
    core.atomic(args.output, results)


if __name__ == '__main__':
    main()
