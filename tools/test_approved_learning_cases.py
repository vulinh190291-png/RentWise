"""Real D1 coverage, opt in with RW_D1_MYSQL=1 and local MySQL credentials.

Only creates fresh randomly named Learning test schemas. Old published SQL is a
test fixture from pinned Git commits. An ordinary checkout with history is needed
for this test, not for the upgrade itself.
"""
import os
import subprocess
import sys
import unittest
from uuid import uuid4

from check_learning_cases import SQL, read_cases
from init_databases import mysql, schema_names

ROOT = SQL.parent
SEED = SQL / "learning-approved-d1.sql"
CASES = ("id,topic,difficulty,clause_text,question,should_clarify+0,"
         "diagnosis_eligible+0,explanation,follow_up_question,active+0")
REVISIONS = {"v1": "2e5e32a898e20fd427a1aa0637ba6f572068a4e1",
             "v2": "86c6d02facfcd36caae2e2e981051dca8bff0b32"}


def old_seed(revision):
    return subprocess.check_output(
        ["git", "show", f"{REVISIONS[revision]}:sql/learning-candidates-b1.sql"], cwd=ROOT
    ).decode("utf-8")


def snapshot(db):
    return mysql(f"SELECT {CASES} FROM training_case ORDER BY id", db)


@unittest.skipUnless(os.getenv("RW_D1_MYSQL") == "1", "opt in for fresh local Learning schemas only")
class ApprovedCasesMySQLTest(unittest.TestCase):
    def new_db(self, label):
        self.assertIn(os.environ.get("MYSQL_HOST", "127.0.0.1"), ("localhost", "127.0.0.1", "::1"))
        db = schema_names("d1_accept_" + uuid4().hex[:12] + "_" + label)["training"]
        self.assertFalse(mysql(f"SELECT schema_name FROM information_schema.schemata WHERE schema_name='{db}'"))
        mysql(f"CREATE DATABASE `{db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        self.assertEqual(mysql("SELECT DATABASE()", db), db)
        mysql((SQL / "fresh" / "learning.sql").read_text(encoding="utf-8"), db)
        print("Created isolated", db, flush=True)
        return db

    def invoke(self, db, *, apply=False, reject=None):
        cmd = [sys.executable, "-B", str(ROOT / "tools" / "upgrade_learning_cases_d1.py"), "--database", db]
        result = subprocess.run(cmd + (["--apply"] if apply else []), capture_output=True,
                                encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
        output = result.stdout + result.stderr
        if reject is None:
            self.assertEqual(result.returncode, 0, output)
        else:
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn(reject, output)
        return output

    def test_fresh_and_both_manual_upgrades(self):
        db = self.new_db("fresh")
        cases_before = snapshot(db).splitlines()
        cards_sql = "SELECT id,topic,title,content FROM learning_card ORDER BY id"
        cards = mysql(cards_sql, db)
        self.assertEqual(len(cards.splitlines()), 5)
        mysql(SEED.read_text(encoding="utf-8"), db)
        self.assertEqual(cards, mysql(cards_sql, db))
        approved = snapshot(db)
        expected_new = ["\t".join(str(int(v)) if isinstance(v, bool) else str(v) for v in row)
                        for _, row in read_cases(SEED, "d1_approved")]
        self.assertEqual(approved.splitlines(), cases_before + expected_new)
        self.assertEqual(mysql("SELECT SUM(active), SUM(active AND diagnosis_eligible) FROM training_case", db),
                         "40\t10")
        self.assertEqual(mysql("SELECT GROUP_CONCAT(id ORDER BY id) FROM training_case WHERE active AND diagnosis_eligible", db),
                         "1,2,3,4,5,6,7,8,9,10")
        firsts = mysql("SELECT MIN(id) FROM training_case WHERE active GROUP BY topic ORDER BY MIN(id)", db)
        self.assertEqual(firsts.splitlines(), ["1", "3", "5", "7", "9"])
        # Compare the entire sorted, topic/difficulty-filtered training pool with the approved rows.
        groups = mysql("SELECT topic,difficulty,GROUP_CONCAT(id ORDER BY id) FROM training_case "
                       "WHERE active AND id BETWEEN 1001 AND 1030 GROUP BY topic,difficulty", db)
        self.assertEqual(len(groups.splitlines()), 15)
        for line in groups.splitlines():
            topic, level, ids = line.split("\t")
            expected_ids = [fields[0] for row in expected_new if (fields := row.split("\t"))[1:3] == [topic, level]]
            self.assertEqual(ids.split(","), expected_ids)
        for revision in REVISIONS:
            with self.subTest(revision=revision):
                db = self.new_db(revision)
                mysql(old_seed(revision), db)
                before = snapshot(db)
                self.assertNotEqual(approved, before)
                self.assertIn(f"revision={revision}, updated=0", self.invoke(db))
                self.assertEqual(before, snapshot(db), "preflight changed existing facts")
                self.assertIn(f"revision={revision}, updated=30", self.invoke(db, apply=True))
                self.assertEqual(approved, snapshot(db))
                self.assertEqual(cards, mysql(cards_sql, db))
                # A legitimate answer after publication must not prevent harmless replay.
                self.add_answer(db)
                # Even an UPDATE that writes the same value would trip this local test-only witness.
                mysql("CREATE TRIGGER forbid_rewriting_final BEFORE UPDATE ON training_case FOR EACH ROW "
                      "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='unexpected UPDATE of approved content'", db)
                self.assertIn("revision=approved, updated=0", self.invoke(db, apply=True))
                self.assertEqual(approved, snapshot(db))
                self.assertEqual(mysql("SELECT COUNT(*) FROM answer_record", db), "1")

    def add_answer(self, db):
        mysql("INSERT INTO answer_record (user_id,case_id,topic,difficulty,correct,selected_clarify,source,answered_at) "
              "SELECT 1,id,topic,difficulty,TRUE,should_clarify,'TRAINING',NOW(6) FROM training_case WHERE id=1001", db)

    def test_refusals_preserve_all_rows(self):
        db = self.new_db("guards")
        v2, v1 = old_seed("v2"), old_seed("v1")

        def tuple_line(seed):
            return next(s for s in seed.splitlines() if s.startswith("(1005,"))

        mysql(v2.replace(tuple_line(v2), tuple_line(v1)), db)  # genuine mixed revision
        def rejected(reason):
            before = snapshot(db)
            self.invoke(db, apply=True, reject=reason)
            self.assertEqual(before, snapshot(db), "partial upgrade after refusal")
        rejected("d1_known_revision")
        mysql("DELETE FROM training_case WHERE id=1005", db)
        rejected("d1_complete_batch")
        mysql(v2, db)  # existing exact rows plus the missing fixture
        mysql("UPDATE training_case SET question=CONCAT(question, ' ') WHERE id=1005", db)
        rejected("d1_known_revision")
        mysql("UPDATE training_case SET question=LEFT(question,CHAR_LENGTH(question)-1) WHERE id=1005", db)
        # Simulate a write-side change after preflight. The tool must abort
        # on the final digest and roll back the entire successful UPDATE.
        mysql("CREATE TRIGGER fail_final_row BEFORE UPDATE ON training_case FOR EACH ROW "
              "SET NEW.question = IF(OLD.id=1030,CONCAT(NEW.question, CHAR(33)),NEW.question)", db)
        rejected("d1_approved_result")
        mysql("DROP TRIGGER fail_final_row", db)
        self.add_answer(db)
        rejected("d1_unreferenced")
        self.assertEqual(mysql("SELECT COUNT(*) FROM answer_record WHERE case_id=1001", db), "1")
        # Simulate a leftover submission where its corresponding fact no longer exists.
        mysql("INSERT INTO training_answer_submission "
              "(user_id,request_id,case_id,selected_clarify,answer_id,topic,difficulty,correct,created_at) "
              "SELECT user_id,'d1-fixture',case_id,selected_clarify,id,topic,difficulty,correct,NOW(6) FROM answer_record;"
              "DELETE FROM answer_record WHERE case_id=1001", db)
        rejected("d1_unreferenced")
        self.assertEqual(mysql("SELECT COUNT(*) FROM training_answer_submission WHERE case_id=1001", db), "1")


if __name__ == "__main__":
    unittest.main()