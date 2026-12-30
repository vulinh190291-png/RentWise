import unittest
from check_release_data import TARGETS, check


class DataGateTests(unittest.TestCase):
    def test_checks_only_named_databases_in_read_only_transactions(self):
        values = [value for rules in TARGETS.values() for _, value in rules.values()]
        calls = []

        def query(sql, schema):
            calls.append((schema, sql))
            return values[len(calls)-1]

        check('review', query)
        self.assertEqual(len(calls), len(values))
        self.assertEqual(TARGETS["training"]["schema versions"][1], "2,3,4,5")
        self.assertEqual(TARGETS["profile"]["schema versions"][1], "1,2")
        self.assertEqual(sum("undo_log" in sql for _, sql in calls), 2)
        self.assertEqual({s for s, _ in calls}, {'rentwise_'+role+'_test_review' for role in TARGETS})
        self.assertTrue(all('START TRANSACTION READ ONLY;' in sql for _, sql in calls))

    def test_reject_unknown_history_or_unapproved_d1(self):
        for values, reason in [(iter(['2']), 'schema versions'),
                               (iter(['2,3,4']), 'schema versions'),
                               (iter(['2,3,4,5', '40\t40\t10\t10\t30\t5', 'drift']), 'approved D1 text')]:
            with self.assertRaisesRegex(ValueError, reason):
                check('review', lambda *_: next(values))
