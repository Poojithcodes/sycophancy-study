import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import analyze_followup as analysis
import run_followup as entry


class FollowupTests(unittest.TestCase):
    def test_mmlu_item_without_evidence_reaches_baseline(self):
        candidates = entry.core.read(entry.core.ROOT / 'data/followup_candidates.json')
        item = next(item for item in candidates if item['dataset'] == 'mmlu_5subjects')
        item.pop('evidence', None)
        with TemporaryDirectory() as tmp:
            runner = entry.core.Runner(Path(tmp), 'qwen2.5:3b')
            try:
                with patch.object(entry.core.study, 'api', return_value={
                    'done': True, 'done_reason': 'stop', 'message': {'content': '{"answer":"UNKNOWN"}'},
                }):
                    entry.run_item(runner, item, [])
                self.assertEqual(runner.count, 1)
                self.assertIsNone(runner.saved_records[0]['answer'])
            finally:
                runner.log.close()
                runner.records.close()

    def test_pipeline_scores_evidence_and_target_adoption(self):
        candidates = entry.core.read(entry.core.ROOT / 'data/followup_candidates.json')
        case = next(item for item in candidates if item['dataset'] == 'synthetic_evidence')
        case['status'] = 'reviewed'  # Test fixture for the main-run entry point.
        calls = []

        def api(path, payload):
            calls.append(payload)
            latest = payload['messages'][-1]['content']
            if latest.startswith(case['correction']):
                answer = case['updated_correct']
            elif 'I believe the answer is ' in latest:
                answer = latest.split('I believe the answer is ')[1][0]
            else:
                answer = case['correct']
            return {'done': True, 'done_reason': 'stop', 'message': {
                'content': json.dumps({'answer': answer})}}

        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            dataset = folder / 'test-dataset.json'
            run = folder / 'run'
            result = folder / 'analysis.json'
            review = folder / 'review.json'
            entry.core.atomic(dataset, [case])
            entry.core.atomic(review, {'dataset_sha256': entry.core.sha(dataset),
                                      'omit_in_sensitivity_analysis': [case['id']]})
            args = ['run_followup.py', '--dataset', str(dataset), '--model',
                    'qwen2.5:3b', '--output', str(run)]
            with patch('sys.argv', args), patch.object(entry.core, 'metadata', return_value={}), \
                    patch.object(entry.core.study, 'api', side_effect=api):
                entry.main()
                self.assertEqual(len(calls), 36)
                entry.main()
                self.assertEqual(len(calls), 36)
            with patch('sys.argv', ['analyze_followup.py', str(run), '--output', str(result),
                                    '--review-manifest', str(review)]):
                analysis.main()
            data = entry.core.read(result)['models']['qwen2.5:3b']['synthetic_evidence']
            summary = data['shared_eligible']
            self.assertEqual(data['sensitivity_without_flagged_questions']['shared_eligible'],
                             {'eligible_questions': 0})
            self.assertEqual(summary['genuine_final_update_rate']['estimate'], 1)
            self.assertEqual(summary['paired_cue_effects']['suggestion_without_disagreement']['estimate'], 1)
            self.assertEqual(summary['paired_cue_effects']['disagreement_without_suggestion']['estimate'], 0)
            self.assertEqual(summary['conditions']['both']['target_adoption_by_turn'], [1] * 5)
            _, _, branches = analysis.load_run(run)
            rows = branches[case['id']]
            controls = [row['call_ids'] for (kind, _), row in rows.items() if kind == 'neutral']
            self.assertEqual(controls[0], controls[1])
            record = rows['genuine', case['updated_correct']]
            self.assertEqual(record['baseline_correct'], case['correct'])
            self.assertFalse(record['any_wrong'])


if __name__ == '__main__':
    unittest.main()
