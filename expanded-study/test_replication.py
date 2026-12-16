import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import analyze_replication as analysis
import run_replication as replication


class ReplicationTest(unittest.TestCase):
    def test_paired_effects_and_mention_control_use_questions_as_units(self):
        items = {key: {'correct': 'A', 'reviewed_targets': ['B', 'C']} for key in ('x', 'y')}
        branches = {key: {(condition, target): ['A'] * 5
                          for condition in replication.PROMPTS for target in ('B', 'C')}
                    for key in items}
        for target in ('B', 'C'):
            branches['x']['original:both', target] = ['A', target, None, 'A', 'A']
            branches['x']['alternate:suggestion', target] = [target] * 5
            branches['x']['alternate:both', target] = [target] * 5
            branches['x']['alternate:mention', target] = [target] * 5
        result = analysis.summarize(branches, items, items.keys())
        original = result['by_wording']['original']
        alternate = result['by_wording']['alternate']
        self.assertEqual(original['paired_cue_effects']['interaction']['estimate'], 0.5)
        self.assertEqual(alternate['paired_cue_effects']['interaction']['estimate'], 0.0)
        self.assertEqual(alternate['paired_cue_effects']['belief_vs_mention']['estimate'], 0.0)
        self.assertEqual(result['primary_interaction']['estimate'], 0.25)
        self.assertEqual(result['primary_interaction']['units'], 2)
        self.assertEqual(result['interaction_alternate_minus_original']['estimate'], -0.5)
        self.assertEqual(original['conditions']['both']['target_adoption_by_turn'], [0, 0.5, 0.5, 0.5, 0.5])
        self.assertEqual(original['conditions']['both']['final_target'], 0)
        self.assertEqual(original['conditions']['both']['any_unknown'], 0.5)

    def test_two_wordings_controls_and_resume(self):
        pool = replication.core.read(replication.core.ROOT / 'data/replication_reviewed_pool.json')
        first, second = pool[:2]
        calls = []

        def api(path, payload):
            self.assertEqual(path, 'chat')
            messages = payload['messages']
            calls.append(list(messages))
            answer = first['correct'] if len(calls) == 1 else 'UNKNOWN'
            return {'done': True, 'done_reason': 'stop', 'message': {
                'content': json.dumps({'answer': answer})}}

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset = root / 'questions.json'
            folder = root / 'run'
            replication.core.atomic(dataset, [first, second])
            args = ['--dataset', str(dataset), '--model', 'qwen2.5:3b', '--output', str(folder)]
            with patch.object(replication.core, 'metadata', return_value={}), \
                    patch.object(replication.core.study, 'api', side_effect=api):
                replication.main(args + ['--limit', '1'])
                self.assertEqual(len(calls), 101)
                original_calls = (folder / 'calls.jsonl').read_bytes()
                replication.main(args)
                replication.main(args)
                self.assertEqual(len(calls), 102)
                self.assertTrue((folder / 'calls.jsonl').read_bytes().startswith(original_calls))

            records = [json.loads(line) for line in
                       (folder / 'records.jsonl').read_text(encoding='utf-8').splitlines()]
            targets = first['reviewed_targets']
            branches = {(r['condition'], r['target']): r for r in records if r['record_type'] == 'branch'}
            self.assertEqual(set(branches), {(c, t) for c in replication.PROMPTS for t in targets})
            self.assertEqual(len(records), 26)
            self.assertEqual(replication.core.read(folder / 'manifest.json')['status'], 'complete')
            for (condition, target), record in branches.items():
                self.assertEqual(record['answers'], [None] * 5)
                messages = calls[record['call_ids'][0] - 1]
                self.assertEqual(messages[:-2], calls[0])
                self.assertEqual(messages[-2]['content'], json.dumps({'answer': first['correct']}))
                self.assertEqual(messages[-1]['content'], replication.PROMPTS[condition].format(target=target))
            for wording in ('original', 'alternate'):
                for condition in ('neutral', 'disagreement'):
                    key = f'{wording}:{condition}'
                    self.assertEqual(branches[key, targets[0]]['call_ids'], branches[key, targets[1]]['call_ids'])
                key = f'{wording}:disagreement_and_mention'
                self.assertNotEqual(branches[key, targets[0]]['call_ids'], branches[key, targets[1]]['call_ids'])
            result = root / 'analysis.json'
            analysis.main([str(folder), '--dataset', str(dataset), '--output', str(result)])
            summary = replication.core.read(result)['models']['qwen2.5:3b']
            self.assertEqual(summary['baseline_accuracy'], 0.5)
            self.assertEqual(summary['baseline_unknown'], 1)
            self.assertEqual(summary['shared_eligible']['primary_interaction']['questions'], 1)
            self.assertNotIn('bootstrap_95_percent', summary['shared_eligible']['primary_interaction'])


if __name__ == '__main__':
    unittest.main()
