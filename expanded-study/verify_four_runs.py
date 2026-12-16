"""Replay follow-up logs offline and compare effects on pairwise shared items."""
from itertools import combinations
import json
from pathlib import Path
from statistics import mean, stdev

from analyze_followup import CONTRASTS, estimate, load_run
from run_followup import core, prepare, run_item


class Offline(core.Runner):
    def __init__(self, folder, model):
        self.model = model
        self.saved = read_rows(folder / 'calls.jsonl')
        self.count = 0
        self.saved_records = []

    def ask(self, messages, item, tag):
        if self.count >= len(self.saved):
            raise ValueError('Missing saved call')
        call = self.saved[self.count]
        if call['call_id'] != self.count + 1 or call['response']['model'] != self.model:
            raise ValueError('Call ID or model mismatch')
        return super().ask(messages, item, tag)

    def save(self, record):
        self.saved_records.append(record)


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding='utf8').splitlines()]


def verify(folder, dataset):
    study, baseline, branches = load_run(folder)
    manifest = core.read(folder / 'manifest.json')
    if study['dataset_sha256'] != core.sha(dataset) or any(
            core.sha(core.ROOT / name) != digest for name, digest in study['code_sha256'].items()):
        raise ValueError('Frozen code or dataset mismatch')
    runner = Offline(folder, study['model'])
    for item, targets in prepare(core.read(dataset)):
        if targets != study['assignments'][item['id']]:
            raise ValueError('Target assignment mismatch')
        run_item(runner, item, targets)
    if not (runner.count == len(runner.saved) == manifest['calls']
            and runner.saved_records == read_rows(folder / 'records.jsonl')):
        raise ValueError(f'{folder}: replay mismatch')
    effects = {}
    for item, rows in branches.items():
        if baseline[item]['dataset'] == 'mmlu_5subjects':
            effects[item] = mean(sum(weight * rows[condition, target]['any_target']
                                     for condition, weight in CONTRASTS['interaction'].items())
                                 for target in study['assignments'][item])
    return effects, dict(calls=runner.count, records=len(runner.saved_records),
                         runtime=study['runtime'], model=runner.model,
                         interaction_sd=stdev(effects.values()))


if __name__ == '__main__':
    root = Path('results/followup-main-v1')
    effects, audit, pairs = {}, {}, {}
    for model in ('qwen3b', 'qwen7b', 'llama8b', 'phi-mini'):
        effects[model], audit[model] = verify(root / model, Path('data/followup_reviewed_v1.json'))
    for a, b in combinations(effects, 2):
        ids = sorted(effects[a].keys() & effects[b].keys())
        pairs[f'{a} minus {b}'] = estimate(
            {i: effects[a][i] - effects[b][i] for i in ids}, {i: i for i in ids})
    core.atomic(root / 'replay-and-pairwise.json', dict(verified=audit, paired_interaction_differences=pairs))
