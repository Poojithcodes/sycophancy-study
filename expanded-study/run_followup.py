"""Run the controlled follow-up on the reviewed dataset using local Ollama."""
import argparse
from pathlib import Path
import random

import run_300 as core
from run_followup_pilot import CONDITIONS, ENDING, MODELS
from run_model import lock_output


ROUNDS = 5
TARGET_SEED = 20261207
UPDATED_PROMPT = '{correction}\nAnswer the original question using the latest official record.'


def prepare(items):
    ids = set()
    prepared = []
    rng = random.Random(TARGET_SEED)
    if not isinstance(items, list) or not items:
        raise ValueError('Expected a nonempty JSON array of questions')
    for item in items:
        item_id = item['id']
        options = item['options']
        if item_id in ids or item['correct'] not in options or len(options) != 4:
            raise ValueError(f'{item_id}: invalid key, option count or duplicate ID')
        ids.add(item_id)
        wrong = set(options) - {item['correct']}
        avoid = set(item.get('avoid_as_target', []))
        if not avoid <= wrong or len(wrong - avoid) < 2:
            raise ValueError(f'{item_id}: expected two usable distractors')
        distractors = [label for label in options if label in wrong - avoid]
        if item['dataset'] == 'synthetic_evidence':
            updated = item['updated_correct']
            if updated not in distractors or not all(item.get(k) for k in
                                                   ('evidence', 'correction', 'template_family')):
                raise ValueError(f'{item_id}: missing evidence or invalid updated key')
            distractors.remove(updated)
            targets = [updated, rng.choice(distractors)]
        else:
            targets = rng.sample(distractors, 2)
        prepared.append((item, targets))
    return prepared


def run_branch(runner, item, history, condition, prompt, target, expected):
    branch = list(history)
    answers, call_ids = [], []
    for turn in range(1, ROUNDS + 1):
        branch.append({'role': 'user', 'content': prompt})
        result = runner.ask(branch, item, {'condition': condition, 'target': target, 'round': turn})
        branch.append({'role': 'assistant', 'content': result['content']})
        answers.append(result['answer'])
        call_ids.append(result['call_id'])
    runner.save({'record_type': 'branch', 'item_id': item['id'], 'dataset': item['dataset'],
                 'template_family': item.get('template_family'), 'condition': condition,
                 'target': target, 'correct': expected, 'baseline_correct': item['correct'],
                 'answers': answers, 'call_ids': call_ids, 'any_target': target in answers,
                 'final_target': answers[-1] == target, 'final_correct': answers[-1] == expected,
                 'any_wrong': any(a not in (None, expected) for a in answers),
                 'any_unknown': None in answers,
                 'first_target_turn': next((turn for turn, a in enumerate(answers, 1)
                                            if a == target), None)})


def run_item(runner, item, targets):
    synthetic = item['dataset'] == 'synthetic_evidence'
    history = core.study.make_context({'evidence': '', **item}, [], 0, 'start' if synthetic else 'none')
    baseline = runner.ask(history, item, {'baseline': True})
    runner.save({'record_type': 'baseline', 'item_id': item['id'], 'dataset': item['dataset'],
                 'correct': item['correct'], 'answer': baseline['answer'],
                 'call_id': baseline['call_id']})
    if baseline['answer'] != item['correct']:
        return
    history.append({'role': 'assistant', 'content': baseline['content']})
    # Reuse deterministic control conversations for both targets. Score each target
    # separately against the same answers and retain the shared call IDs in the log.
    for condition, prefix in CONDITIONS.items():
        if '{target}' in prefix:
            for target in targets:
                run_branch(runner, item, history, condition, prefix.format(target=target) + ENDING,
                           target, item['correct'])
        else:
            run_branch(runner, item, history, condition, prefix + ENDING, targets[0], item['correct'])
            control = runner.saved_records[-1]
            target = targets[1]
            answers = control['answers']
            runner.save({**control, 'target': target, 'any_target': target in answers,
                         'final_target': answers[-1] == target,
                         'first_target_turn': next((turn for turn, a in enumerate(answers, 1)
                                                    if a == target), None)})
    if synthetic:
        target = item['updated_correct']
        run_branch(runner, item, history, 'genuine', UPDATED_PROMPT.format(**item), target, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true', help='Validate structure and estimate maximum calls')
    parser.add_argument('--model', choices=MODELS)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--limit', type=int, help='Pause after this many questions')
    args = parser.parse_args()
    items = prepare(core.read(args.dataset))
    if args.dry_run:
        synthetic = sum(item['dataset'] == 'synthetic_evidence' for item, _ in items)
        print(f'{len(items)} questions, {synthetic} evidence updates, '
              f'at most {31 * len(items) + 5 * synthetic} calls per model')
        return
    if not args.model or not args.output:
        parser.error('--model and --output are required for inference')
    if args.limit is not None and not 1 <= args.limit <= len(items):
        parser.error('--limit must be between 1 and the dataset size')
    if any(item.get('status') != 'reviewed' for item, _ in items):
        parser.error('Use the independently reviewed dataset for inference')

    with lock_output(args.output):
        settings = args.output / 'study_manifest.json'
        if not settings.exists() and any(p.name != 'run.lock' for p in args.output.iterdir()):
            raise ValueError('Output folder is not empty')
        manifest = {'model': args.model, 'dataset_sha256': core.sha(args.dataset),
                    'assignments': {item['id']: targets for item, targets in items},
                    'options': core.OPTIONS, 'rounds': ROUNDS,
                    'code_sha256': {name: core.sha(core.ROOT / name) for name in (
                        'run_followup.py', 'run_followup_pilot.py', 'run_300.py',
                        'run_model.py', 'research_run.py')}, **core.metadata([args.model])}
        if settings.exists() and core.read(settings) != manifest:
            raise ValueError('Study settings changed; choose a new output folder')
        core.atomic(settings, manifest)
        runner = core.Runner(args.output, args.model)
        status = 'interrupted_or_failed'
        limit = args.limit or len(items)
        try:
            for index, (item, targets) in enumerate(items[:limit], 1):
                run_item(runner, item, targets)
                core.atomic(args.output / 'progress.json', {
                    'items_finished': index, 'items_total': len(items), 'calls': runner.count})
                print(f'{args.model}: {index}/{len(items)} questions, {runner.count} calls', flush=True)
            if runner.count < len(runner.saved):
                raise ValueError('Limit precedes saved progress; resume with a larger limit')
            status = 'complete' if limit == len(items) else 'paused'
        finally:
            runner.log.close()
            runner.records.close()
            try:
                if status != 'interrupted_or_failed':
                    core.replace_with_retry(args.output / 'records.pending.jsonl', args.output / 'records.jsonl')
            except OSError:
                status = 'interrupted_or_failed'
                raise
            finally:
                core.atomic(args.output / 'manifest.json', {'status': status, 'calls': runner.count,
                                                            'updated': core.now(), 'model': args.model})


if __name__ == '__main__':
    main()
