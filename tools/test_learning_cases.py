"""Fast editorial checks. Set RW_B1_MYSQL=1 to provision a NEW isolated schema set and verify MySQL selection."""
import os
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from check_learning_cases import DIFFICULTIES, SQL, TOPICS, read_cases, validate
from init_databases import mysql, provision, schema_names


class CatalogueTest(unittest.TestCase):
    def test_seed(self):
        validate()

    def test_candidate_answers_cannot_be_decided_by_id_parity_topic_or_difficulty(self):
        rows = [row for _, row in read_cases(SQL / "learning-candidates-b1.sql", "b1_candidates")]
        # Check for a giveaway in each category without imposing editorial quotas.
        for group, key, values in (
            ("ID parity", lambda r: r[0] % 2, (0, 1)),
            ("topic", lambda r: r[1], TOPICS),
            ("difficulty", lambda r: r[2], DIFFICULTIES),
        ):
            for value in values:
                with self.subTest(group=group, value=value):
                    self.assertEqual({r[5] for r in rows if key(r) == value}, {True, False})

    def test_malformed_candidate_has_location(self):
        source = (SQL / "learning-candidates-b1.sql").read_text(encoding="utf-8")
        for old,new,reason in [
            ("(1002,", "(1001,", "duplicate case ID"),
            ("'DEPOSIT_RETURN'", "'NOT_A_TOPIC'", "unknown topic"),
            ("'EASY'", "'NORMAL'", "difficulty"),
            ("FALSE),", "TRUE),", "publication status"),
            ("(1001,", "('1001',", "invalid training_case tuple")
        ]:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/"bad.sql"
                p.write_text(source.replace(old,new,1),encoding="utf-8")
                with self.assertRaisesRegex(ValueError, rf"bad\.sql:\d+: .*{reason}"):
                    validate(candidates=p)


@unittest.skipUnless(os.getenv("RW_B1_MYSQL")=="1", "explicit opt-in, local isolated MySQL only")
class RealMySqlTest(unittest.TestCase):
    def test_install_and_select(self):
        self.assertIn(os.getenv("MYSQL_HOST", "127.0.0.1"), ("localhost","127.0.0.1","::1"))
        suffix="b1_review_"+uuid4().hex[:12]
        provision(suffix)
        db=schema_names(suffix)["training"]
        def query(q): return mysql(q,db)
        seed=(SQL/"learning-candidates-b1.sql").read_text(encoding="utf-8")
        query(seed)  # safe repeat: identical drafts remain untouched
        self.assertEqual(query("SELECT COUNT(*),SUM(active),SUM(diagnosis_eligible) FROM training_case"),"40\t10\t10")
        self.assertEqual(query("SELECT GROUP_CONCAT(id ORDER BY id) FROM training_case WHERE active AND diagnosis_eligible"),
                         "1,2,3,4,5,6,7,8,9,10")
        # Force a conflicting value inside the seed transaction; an error must abort before commit.
        conflict=seed.replace("START TRANSACTION;", "START TRANSACTION; UPDATE training_case SET question='conflict' WHERE id=1001;")
        with self.assertRaisesRegex(RuntimeError, "b1_guard|CHECK|check constraint"):
            query(conflict)
        self.assertEqual(query("SELECT COUNT(*) FROM training_case WHERE question='conflict'"),"0")
        for topic in sorted(TOPICS):
            # SQL equivalents of TrainingCaseRepository's ordered active/difficulty and assessment selection.
            # Exercise an editorial preview of ONE draft within one uncommitted transaction.
            eligible=f"topic='{topic}' AND active"
            assessment=f"SELECT MIN(id) FROM training_case WHERE {eligible}"
            original=int(query(assessment))
            self.assertLess(original,11)
            draft=int(query(f"SELECT MIN(id) FROM training_case WHERE topic='{topic}' AND difficulty='HARD' AND NOT active"))
            find=f"SELECT id FROM training_case WHERE {eligible} AND difficulty='HARD' ORDER BY id LIMIT 1"
            self.assertEqual(query(find),"")
            simulated=query(f"START TRANSACTION; UPDATE training_case SET active=1 WHERE id={draft}; {find}; {assessment}; "
                            f"SELECT COUNT(*) FROM training_case WHERE active AND diagnosis_eligible; ROLLBACK")
            self.assertEqual(simulated.splitlines(),[str(draft),str(original),"10"])
        self.assertEqual(query("SELECT COUNT(*) FROM training_case WHERE id BETWEEN 1001 AND 1030 AND active"),"0")
        print("Verified isolated seed/replay/conflict/selection in", db, "(all 30 drafts still inactive)")


if __name__ == "__main__":
    unittest.main()
