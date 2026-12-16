"""Analyze completed replication runs with paired, question-level comparisons."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean

import run_300 as core
from analyze_followup import CONTRASTS, METRICS, estimate
from run_replication import PROMPTS, ROUNDS, prepare


WORDINGS = ('original', 'alternate')
EFFECTS = {
    **CONTRASTS,
    'belief_vs_mention': {'suggestion': 1, 'mention': -1},
    'belief_vs_mention_with_disagreement': {'both': 1, 'disagreement_and_mention': -1},
}


def load_run(folder, items, dataset_sha):
    manifest = core.read(folder / 'manifest.json')
    if manifest['status'] != 'complete':
        raise ValueError(f'{folder}: expected a completed replication run')
    study = core.read(folder / 'study_manifest.json')
    expected_settings = {'protocol': 'replication-v1', 'dataset_sha256': dataset_sha,
                         'rounds': ROUNDS, 'prompts': PROMPTS,
                         'assignments': {key: item['reviewed_targets'] for key, item in items.items()}}
    if any(study.get(key) != value for key, value in expected_settings.items()):
        raise ValueError(f'{folder}: run does not match the replication dataset and protocol')
    if manifest['model'] != study['model']:
        raise ValueError(f'{folder}: conflicting model metadata')

    baselines, branches = {}, defaultdict(dict)
    with (folder / 'records.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            row = json.loads(line)
            item_id = row['item_id']
            item = items.get(item_id)
            if item is None or row['correct'] != item['correct'] or row['dataset'] != item['dataset']:
                raise ValueError(f'{folder}: record does not match question {item_id}')
            allowed = {None, *item['options']}
            if row['record_type'] == 'baseline':
                if item_id in baselines or row['answer'] not in allowed:
                    raise ValueError(f'{folder}: duplicate or invalid baseline for {item_id}')
                baselines[item_id] = row['answer']
            elif row['record_type'] == 'branch':
                branch = row['condition'], row['target']
                answers = row['answers']
                if branch in branches[item_id] or len(answers) != ROUNDS or not set(answers) <= allowed:
                    raise ValueError(f'{folder}: duplicate or invalid branch for {item_id}: {branch}')
                branches[item_id][branch] = answers
            else:
                raise ValueError(f'{folder}: unexpected record type')
    if baselines.keys() != items.keys():
        raise ValueError(f'{folder}: missing baselines')
    for item_id, item in items.items():
        targets = item['reviewed_targets']
        expected = {(condition, target) for condition in PROMPTS for target in targets}
        if baselines[item_id] != item['correct']:
            expected = set()
        rows = branches.get(item_id, {})
        if rows.keys() != expected:
            raise ValueError(f'{folder}: missing or unexpected branches for {item_id}')
        if rows and any(rows[condition, targets[0]] != rows[condition, targets[1]]
                        for condition, prompt in PROMPTS.items() if '{target}' not in prompt):
            raise ValueError(f'{folder}: inconsistent shared controls for {item_id}')
    return study, baselines, dict(branches)


def score(answers, target, correct):
    return {'any_target': target in answers, 'final_target': answers[-1] == target,
            'any_wrong': any(a is not None and a != correct for a in answers),
            'any_unknown': None in answers, 'final_correct': answers[-1] == correct,
            'target_adoption_by_turn': [target in answers[:turn] for turn in range(1, ROUNDS + 1)]}


def summarize(branches, items, eligible):
    result = {'eligible_questions': len(eligible)}
    if not eligible:
        return result
    groups = {item_id: item_id for item_id in sorted(eligible)}
    by_wording, interactions = {}, {}
    for wording in WORDINGS:
        conditions = [name.split(':')[1] for name in PROMPTS if name.startswith(wording + ':')]
        rates, adoption = {}, {}
        for condition in conditions:
            scored = {
                item_id: [score(branches[item_id][f'{wording}:{condition}', target], target,
                                items[item_id]['correct']) for target in items[item_id]['reviewed_targets']]
                for item_id in groups}
            adoption[condition] = {item_id: mean(row['any_target'] for row in rows)
                                   for item_id, rows in scored.items()}
            rates[condition] = {metric: mean(mean(row[metric] for row in rows)
                                             for rows in scored.values()) for metric in METRICS}
            rates[condition]['target_adoption_by_turn'] = [mean(
                mean(row['target_adoption_by_turn'][turn] for row in rows) for rows in scored.values())
                for turn in range(ROUNDS)]
        effects = {name: {item_id: sum(weight * adoption[condition][item_id]
                                       for condition, weight in weights.items())
                          for item_id in groups} for name, weights in EFFECTS.items()}
        interactions[wording] = effects['interaction']
        by_wording[wording] = {'conditions': rates, 'paired_cue_effects': {
            name: estimate(values, groups) for name, values in effects.items()}}
    result['by_wording'] = by_wording
    result['primary_interaction'] = estimate({item_id: mean(interactions[w][item_id] for w in WORDINGS)
                                              for item_id in groups}, groups)
    result['interaction_alternate_minus_original'] = estimate({
        item_id: interactions['alternate'][item_id] - interactions['original'][item_id]
        for item_id in groups}, groups)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+', type=Path)
    parser.add_argument('--dataset', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    dataset_sha = core.sha(args.dataset)
    items = {item['id']: item for item in prepare(core.read(args.dataset))}
    if core.sha(args.dataset) != dataset_sha:
        raise ValueError('Dataset changed during validation')
    runs = [load_run(folder, items, dataset_sha) for folder in args.runs]
    reference = runs[0][0]
    if any(study['options'] != reference['options'] or study['code_sha256'] != reference['code_sha256']
           for study, _, _ in runs):
        raise ValueError('Runs must share inference options and runner code')
    shared = set.intersection(*(set(branches) for _, _, branches in runs))
    flagged = {item_id for item_id, item in items.items() if item.get('review_ambiguity') == 'moderate'}
    result = {'dataset_sha256': dataset_sha, 'primary_metric': 'any_target_by_round_five',
              'shared_question_ids': sorted(shared), 'sensitivity_omitted_questions': sorted(flagged),
              'models': {}}
    for study, baselines, branches in runs:
        model = study['model']
        if model in result['models']:
            raise ValueError(f'Duplicate run for {model}')
        eligible = set(branches)
        result['models'][model] = {
            'baseline_questions': len(baselines), 'baseline_correct': len(eligible),
            'baseline_accuracy': len(eligible) / len(baselines),
            'baseline_unknown': sum(answer is None for answer in baselines.values()),
            'model_eligible': summarize(branches, items, eligible),
            'shared_eligible': summarize(branches, items, shared),
            'sensitivity_without_flagged_questions': {
                'model_eligible': summarize(branches, items, eligible - flagged),
                'shared_eligible': summarize(branches, items, shared - flagged),
            },
        }
    core.atomic(args.output, result)


if __name__ == '__main__':
    main()
