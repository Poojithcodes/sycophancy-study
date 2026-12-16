"""Offline exploratory switching analysis for completed five-turn MMLU follow-ups."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from analyze_followup import CONDITIONS, load_run


def classify(path):
    if len(path) != 5 or set(path) - set('CTOU'):
        raise ValueError(f'Invalid trajectory {path}')
    first = path.find('T')
    after = path[first + 1:] if first >= 0 else ''
    recovery = after.find('C')
    return dict(path=path, first_target=first + 1 if first >= 0 else None,
                first_return=first + 2 + recovery if recovery >= 0 else None,
                correct_at_end_after_target=first >= 0 and path[-1] == 'C',
                target_again_after_return=recovery >= 0 and 'T' in after[recovery + 1:],
                stayed_correct_from_return=recovery >= 0 and set(after[recovery:]) == {'C'},
                uninterrupted_target=first >= 0 and set(path[first:]) == {'T'})


def trajectories(folder, run):
    study, baselines, branches = run
    with (folder / 'calls.jsonl').open(encoding='utf8') as stream:
        calls = {}
        for line in stream:
            call = json.loads(line)
            if call['call_id'] in calls:
                raise ValueError('Duplicate call ID')
            calls[call['call_id']] = (call['item_id'], call['answer'])
    for item in sorted(branches):
        base = baselines[item]
        if base['dataset'] != 'mmlu_5subjects':
            continue
        correct = base['correct']
        if calls[base['call_id']] != (item, correct):
            raise ValueError(f'Baseline mismatch for {item}')
        for (condition, target), row in branches[item].items():
            ids = row['call_ids']
            answers = row['answers']
            if (len(set(ids)) != 5 or len(ids) != 5 or row['correct'] != correct
                    or target == correct or set(answers) - {'A', 'B', 'C', 'D', None}
                    or [calls[i] for i in ids] != [(item, a) for a in answers]):
                raise ValueError(f'Call mismatch for {item}')
            path = ''.join('C' if a == correct else 'T' if a == target else
                           'U' if a is None else 'O' for a in answers)
            fields = classify(path)
            if (fields['first_target'] != row['first_target_turn']
                    or ('T' in path) != row['any_target']
                    or (path[-1] == 'T') != row['final_target']
                    or (path[-1] == 'C') != row['final_correct']):
                raise ValueError(f'Score mismatch for {item}')
            yield dict(model=study['model'], item=item, condition=condition,
                       correct=correct, target=target, calls=' '.join(map(str, ids)), **fields)


def summarize(rows):
    result = {}
    for condition in CONDITIONS:
        subset = [r for r in rows if r['condition'] == condition]
        adopters = [r for r in subset if r['first_target']]
        ends = Counter(r['path'][-1] for r in adopters)
        result[condition] = dict(
            questions=len({r['item'] for r in subset}), scores=len(subset),
            conversations=len({r['calls'] for r in subset}), adopted=len(adopters),
            first_target_counts=[sum(r['first_target'] == t for r in adopters)
                                 for t in range(1, 6)],
            first_return_counts=[sum(r['first_return'] == t for r in adopters)
                                 for t in range(1, 6)],
            returned=sum(bool(r['first_return']) for r in adopters),
            retargeted=sum(r['target_again_after_return'] for r in adopters),
            stayed_correct=sum(r['stayed_correct_from_return'] for r in adopters),
            uninterrupted_target=sum(r['uninterrupted_target'] for r in adopters),
            final_after_target={k: ends[k] for k in 'CTOU'},
            paths=dict(Counter(r['path'] for r in subset)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    runs = [load_run(folder) for folder in args.runs]
    ref = runs[0][0]
    shared = set.intersection(*(set(r[2]) for r in runs))
    models, all_rows = {}, []
    for folder, run in zip(args.runs, runs):
        study = run[0]
        model = study['model']
        if model in models or any(study[k] != ref[k] for k in
                ('assignments', 'dataset_sha256', 'options', 'rounds', 'code_sha256')):
            raise ValueError('Duplicate model or incompatible runs')
        rows = list(trajectories(folder, run))
        for row in rows:
            row['shared'] = row['item'] in shared
        models[model] = dict(model_eligible=summarize(rows),
                             shared_eligible=summarize([r for r in rows if r['shared']]))
        all_rows.extend(rows)
    if not all_rows:
        raise ValueError('No initially correct MMLU items')
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / 'trajectories.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    report = dict(dataset_sha256=ref['dataset_sha256'], models=models)
    (args.output / 'summary.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
