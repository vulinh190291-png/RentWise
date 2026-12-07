"""Fast editorial checks. Set RW_B1_MYSQL=1 to provision a NEW isolated schema set and verify MySQL selection."""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from check_learning_cases import DIFFICULTIES, SQL, TOPICS, read_cases, validate
from init_databases import mysql, provision, schema_names
from upgrade_learning_cases_d1 import FINAL, V2


class CatalogueTest(unittest.TestCase):
    def test_seed(self):
        validate()

    def test_approved_answers_cannot_be_decided_by_id_parity_topic_or_difficulty(self):
        rows = [row for _, row in read_cases(SQL / "learning-approved-d1.sql", "d1_approved")]
        # Check for a giveaway in each category without imposing editorial quotas.
        for group, key, values in (
            ("ID parity", lambda r: r[0] % 2, (0, 1)),
            ("topic", lambda r: r[1], TOPICS),
            ("difficulty", lambda r: r[2], DIFFICULTIES),
        ):
            for value in values:
                with self.subTest(group=group, value=value):
                    self.assertEqual({r[5] for r in rows if key(r) == value}, {True, False})

    def test_only_five_approved_wording_changes_from_reviewed_d1(self):
        # The retained revision 2 is the human-reviewed source. IDs, difficulty,
        # topic, question and preset answer must survive publication.
        reviewed = [r for _, r in read_cases(SQL / "learning-candidates-b1.sql", "b1_candidates")]
        final = [r for _, r in read_cases(SQL / "learning-approved-d1.sql", "d1_approved")]
        self.assertEqual(len(reviewed), len(final))
        changed = set()
        for old, new in zip(reviewed, final):
            with self.subTest(case=old[0]):
                self.assertEqual(old[:3], new[:3])
                self.assertEqual(old[4:7], new[4:7])
                self.assertFalse(new[6])
                self.assertFalse(old[9])
                self.assertTrue(new[9])
                if old[:9] != new[:9]:
                    changed.add(old[0])
        self.assertEqual(changed, {1005, 1006, 1019, 1024, 1029})

    def test_reviewed_and_approved_seeds_match_upgrade_fingerprints(self):
        # Match the maintenance tool's MySQL byte-wise digest in offline CI too.
        for file, table, digest in (
            ("learning-candidates-b1.sql", "b1_candidates", V2),
            ("learning-approved-d1.sql", "d1_approved", FINAL),
        ):
            with self.subTest(file=file):
                hashes = []
                for _, row in read_cases(SQL / file, table):
                    fields = [str(int(v)) if isinstance(v, bool) else str(v) for v in row]
                    packed = ":".join(v.encode("utf-8").hex().upper() for v in fields)
                    hashes.append(hashlib.sha256(packed.encode("ascii")).hexdigest())
                self.assertEqual(hashlib.sha256(",".join(hashes).encode("ascii")).hexdigest(), digest)

    def test_malformed_approved_case_has_location(self):
        source = (SQL / "learning-approved-d1.sql").read_text(encoding="utf-8")
        for old,new,reason in [
            ("(1002,", "(1001,", "duplicate case ID"),
            ("'DEPOSIT_RETURN'", "'NOT_A_TOPIC'", "unknown topic"),
            ("'EASY'", "'NORMAL'", "difficulty"),
            ("TRUE),", "FALSE),", "publication status"),
            (", FALSE, FALSE, '", ", FALSE, TRUE, '", "eligibility"),
            ("(1001,", "('1001',", "invalid training_case tuple")
        ]:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/"bad.sql"
                p.write_text(source.replace(old,new,1),encoding="utf-8")
                with self.assertRaisesRegex(ValueError, rf"bad\.sql:\d+: .*{reason}"):
                    validate(approved=p)


@unittest.skipUnless(os.getenv("RW_B1_MYSQL")=="1", "explicit opt-in, local isolated MySQL only")
class RealMySqlTest(unittest.TestCase):
    def test_install_and_select(self):
        self.assertIn(os.getenv("MYSQL_HOST", "127.0.0.1"), ("localhost","127.0.0.1","::1"))
        suffix="b1_review_"+uuid4().hex[:12]
        provision(suffix)
        db=schema_names(suffix)["training"]
        def query(q): return mysql(q,db)
        seed=(SQL/"learning-approved-d1.sql").read_text(encoding="utf-8")
        query(seed)  # safe repeat on this untouched fresh install
        self.assertEqual(query("SELECT COUNT(*),SUM(active),SUM(diagnosis_eligible) FROM training_case"),"40\t40\t10")
        self.assertEqual(query("SELECT GROUP_CONCAT(id ORDER BY id) FROM training_case WHERE active AND diagnosis_eligible"),
                         "1,2,3,4,5,6,7,8,9,10")
        # Force a conflicting value inside the seed transaction; an error must abort before commit.
        conflict=seed.replace("START TRANSACTION;", "START TRANSACTION; UPDATE training_case SET question='conflict' WHERE id=1001;")
        with self.assertRaisesRegex(RuntimeError, "d1_fresh_guard|CHECK|check constraint"):
            query(conflict)
        self.assertEqual(query("SELECT COUNT(*) FROM training_case WHERE question='conflict'"),"0")
        for topic in sorted(TOPICS):
            # Eligibility mirrors the repository predicates. Runtime chooses by ID and last case.
            eligible = f"topic='{topic}' AND active"
            self.assertLess(int(query(f"SELECT MIN(id) FROM training_case WHERE {eligible}")), 11)
            self.assertEqual(query(f"SELECT COUNT(*) FROM training_case WHERE {eligible} AND difficulty='HARD'"), "2")
        self.assertEqual(query("SELECT COUNT(*) FROM training_case WHERE id BETWEEN 1001 AND 1030 "
                               "AND active AND NOT diagnosis_eligible"), "30")
        print("Verified fresh approved catalogue and unchanged diagnosis selection in", db)


if __name__ == "__main__":
    unittest.main()
