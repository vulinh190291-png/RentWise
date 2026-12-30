"""Offline checks for the recovery boundary; no MySQL or Docker required."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import Mock

from database_recovery import (FORMAT, ROOT, VERSIONS, archive_dir, check_archive_pair, checked_rows,
                               inventory, layout, restore, sql_row)
from init_databases import schema_names


class RecoveryBoundary(unittest.TestCase):
    def test_trusted_ddl_has_known_tables(self):
        tables = layout()
        self.assertEqual({k: len(v) for k, v in tables.items()}, {"training": 17, "profile": 5, "content": 5})
        self.assertIn("assessment_revision", tables["training"]["diagnosis_session"])
        self.assertIn("assessment_report", tables["training"])
        self.assertIn("assessment_snapshot", tables["profile"])
        self.assertEqual(tables["profile"]["undo_log"], tables["training"]["undo_log"])
        self.assertIn("ux_undo_log", tables["profile"]["undo_log"])
        self.assertNotIn("undo_log", tables["content"])

    def test_unexpected_table_engine_refused(self):
        db = Mock()
        db.query.side_effect = ["utf8mb4_unicode_ci", "known", "1"]
        with self.assertRaises(ValueError):
            inventory(db, "rentwise_profile_test_example", ("known",))
        self.assertIn("engine!='InnoDB'", db.query.call_args.args[0])

    def test_unfinished_at_cleanup_or_unpaired_report_refused(self):
        for responses, reason in [(["1"], "undo_log"), (["0", "1"], "undo_log"),
                                  (["0", "0", "1\t1\t0"], "do not match"),
                                  (["0", "0", "0\t1\t0"], "do not match")]:
            with self.subTest(responses=responses):
                db = Mock()
                db.query.side_effect = responses
                with self.assertRaisesRegex(ValueError, reason):
                    check_archive_pair(db, schema_names("fixture"))

    def test_old_format_wrong_versions_or_altered_schema_refused_before_connect(self):
        tables = {f"{r}.{t}": {"ddl": "0" * 64, "width": 1} for r, ts in layout().items() for t in ts}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            client = Mock()
            for fmt, versions, reason in (("rentwise-fresh-v1", VERSIONS, "unsupported"),
                                          ("rentwise-fresh-v2", VERSIONS, "unsupported"),
                                          (FORMAT, dict(VERSIONS, training="2,3"), "unsupported"),
                                          (FORMAT, VERSIONS, "incompatible table structure")):
                (path / "manifest.json").write_text(json.dumps(
                    {"format": fmt, "versions": versions, "tables": tables}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, reason):
                    restore(client, schema_names("fixture"), path)
                client.query.assert_not_called()

    def test_archive_and_suffix_guards(self):
        with self.assertRaises(ValueError):
            archive_dir(ROOT / "artifacts")
        with self.assertRaises(ValueError):
            schema_names("some/path")

    def test_corrupt_member_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            member = Path(folder) / "known.rows"
            member.write_bytes(b'["41"]\n')
            with self.assertRaisesRegex(ValueError, "checksum/count mismatch"):
                list(checked_rows(member, {"rows": 1, "sha256": "0" * 64}))

    def test_data_fields_only(self):
        with self.assertRaisesRegex(ValueError, "invalid encoded field"):
            sql_row(["unencoded"], [("name", "varchar", "")])
        with self.assertRaisesRegex(ValueError, "width"):
            sql_row([], [("id", "bigint", "PRI")])
        self.assertEqual(sql_row(["30", None], [("flag", "bit", ""), ("value", "int", "")]),
                         "(CAST(CONVERT(UNHEX('30') USING utf8mb4) AS UNSIGNED),NULL)")


if __name__ == "__main__":
    unittest.main()
