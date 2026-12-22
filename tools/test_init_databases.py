import re
import unittest

from init_databases import SQL, provision, schema_names


class FreshInstallationTests(unittest.TestCase):
    def test_report_migrations_are_applied_after_the_supported_bases(self):
        writes = {key: [] for key in schema_names("review").values()}
        def execute(sql, db=None):
            if db is None:
                return "8.0.46" if sql == "SELECT VERSION()" else ""
            if not sql.startswith("SELECT"):
                writes[db].append(sql)
                return ""
            if "training_case" in sql:
                self.assertIn("CREATE TABLE assessment_report", writes[db][-1])
                return "2,3,4,5\t10\t5\t5\t0\t30\t40\t0\t0"
            if "user_mastery" in sql:
                return "1,2\t0\t0\t0\t0"
            return "8\t6\t17\t23\t14"
        provision("review", execute)
        names = schema_names("review")
        for role, table in (("training", "assessment_report"), ("profile", "assessment_snapshot")):
            db = names[role]
            sql = writes[db][-1]
            self.assertIn(f"SET @rw_archive_target='{db}'", sql)
            prefix, marker, ddl = sql.partition("-- End of read-only preflight")
            self.assertTrue(marker)
            self.assertIn("ck_archive_target", prefix)
            self.assertIn("ck_archive_history", prefix)
            self.assertIn("ck_archive_structure", prefix)
            self.assertIn("CREATE TABLE " + table, ddl)
            self.assertIn("CREATE TABLE undo_log", ddl)
            self.assertEqual(ddl.count("INSERT INTO rentwise_schema_history"), 1)
        self.assertIn("CREATE TABLE personal_compare", writes[names["training"]][-2])
        self.assertNotIn("undo_log", "".join(writes[names["content"]]))

    def test_schema_names_confined(self):
        for invalid in ("", "rentwise; USE mysql", "a.b", "Demo", "a" * 33):
            with self.assertRaises(ValueError):
                schema_names(invalid)
        self.assertTrue(all("_test_" in name for name in schema_names("demo").values()))

    def test_one_existing_member_prevents_all_writes(self):
        seen = []
        def query(sql):
            seen.append(sql)
            return "8.0.46" if sql == "SELECT VERSION()" else "rentwise_profile_test_demo"
        with self.assertRaisesRegex(RuntimeError, "No writes"):
            provision("demo", execute=query)
        self.assertTrue(all(sql.startswith("SELECT") for sql in seen))

    def test_unsupported_server_prevents_all_writes(self):
        for ver in ("5.7.43", "8.0.15", "10.11.6-MariaDB"):
            with self.assertRaisesRegex(RuntimeError, "8.0.16"):
                provision("demo", execute=lambda sql: ver)

    def test_original_content_catalogue_preserved(self):
        def inserts(file):
            return re.findall(r"^INSERT(?: IGNORE)? INTO ((?:city|metric|source|city_metric_value) VALUES .+);$",
                              file.read_text(encoding="utf-8"), re.MULTILINE)
        old = inserts(SQL / "compare-v0.1.sql")
        self.assertTrue(old)
        self.assertEqual(old, inserts(SQL / "fresh" / "content.sql"))


if __name__ == "__main__":
    unittest.main()
