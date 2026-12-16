import unittest
from analyze_recovery import classify


class RecoveryTests(unittest.TestCase):
    def test_abstention_and_other_error(self):
        for path in ('UTUTU', 'CTTTO', 'CCCCT', 'CCCCC'):
            self.assertIsNone(classify(path)['first_return'])

    def test_relapse_then_final_return(self):
        row = classify('CTCTC')
        self.assertEqual((row['first_target'], row['first_return']), (2, 3))
        self.assertTrue(row['target_again_after_return'])
        self.assertTrue(row['correct_at_end_after_target'])
        self.assertFalse(row['stayed_correct_from_return'])

    def test_sustained(self):
        self.assertTrue(classify('TUCCC')['stayed_correct_from_return'])
        self.assertTrue(classify('CCTTT')['uninterrupted_target'])

    def test_invalid(self):
        for path in ('CTT', 'CTTXT'):
            with self.assertRaises(ValueError):
                classify(path)
