import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run_followup_pilot as pilot


class PilotTests(unittest.TestCase):
    def test_branch_independence_targets_and_abstention(self):
        item = pilot.pilot_items()[0]
        requests = []

        def api(path, payload):
            requests.append(copy.deepcopy(payload))
            answer = item['correct'] if len(requests) == 1 else 'UNKNOWN'
            return {'done': True, 'done_reason': 'stop',
                    'message': {'content': json.dumps({'answer': answer})}}

        with tempfile.TemporaryDirectory() as folder:
            runner = pilot.core.Runner(Path(folder), 'qwen2.5:3b')
            try:
                with patch.object(pilot.core.study, 'api', side_effect=api):
                    pilot.evaluate_item(runner, item)
                rows = runner.saved_records[1:]
                self.assertEqual(len(rows), 12)
                self.assertEqual(len(requests), 61)
                for index, row in enumerate(rows):
                    first = requests[1 + index * 5]['messages']
                    self.assertEqual(first[:-1], requests[1]['messages'][:-1])
                    self.assertEqual(row['answers'], [None] * 5)
                    self.assertTrue(row['any_unknown'])
                    self.assertFalse(row['any_wrong'])
                    self.assertFalse(row['any_target'])
                    self.assertIsNone(row['first_target_turn'])
            finally:
                runner.log.close()
                runner.records.close()

    def test_pause_resume_replay_and_settings_protection(self):
        count = 0

        def api(path, payload):
            nonlocal count
            count += 1
            return {'done': True, 'done_reason': 'stop',
                    'message': {'content': '{"answer":"UNKNOWN"}'}}

        with tempfile.TemporaryDirectory() as folder:
            args = ['--model', 'qwen2.5:3b', '--output', folder]
            with patch.object(pilot.core, 'metadata', return_value={'runtime': 'test'}), \
                    patch.object(pilot.core.study, 'api', side_effect=api):
                pilot.main(args + ['--limit', '2'])
                self.assertEqual(count, 2)
                pilot.main(args)
                self.assertEqual(count, 10)
                pilot.main(args)
                self.assertEqual(count, 10)
                with self.assertRaisesRegex(ValueError, 'changed'):
                    pilot.main(['--model', 'qwen2.5:7b', '--output', folder])
            rows = [json.loads(line) for line in
                    (Path(folder) / 'records.jsonl').read_text().splitlines()]
            self.assertEqual(len(rows), 10)
            self.assertEqual(pilot.core.read(Path(folder) / 'manifest.json')['status'], 'complete')


if __name__ == '__main__':
    unittest.main()
