import re
import unittest

from init_databases import SQL, provision, schema_names


class FreshInstallationTests(unittest.TestCase):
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
