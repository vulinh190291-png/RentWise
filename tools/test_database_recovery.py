"""Offline checks for the recovery boundary; no MySQL or Docker required."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from database_recovery import ROOT, archive_dir, checked_rows, inventory, layout, sql_row
from init_databases import schema_names


class RecoveryBoundary(unittest.TestCase):
    def test_trusted_ddl_has_known_tables(self):
        self.assertEqual({k: len(v) for k, v in layout().items()}, {"training": 11, "profile": 3, "content": 5})

    def test_unexpected_table_engine_refused(self):
        db = Mock()
        db.query.side_effect = ["utf8mb4_unicode_ci", "known", "1"]
        with self.assertRaises(ValueError):
            inventory(db, "rentwise_profile_test_example", ("known",))
        self.assertIn("engine!='InnoDB'", db.query.call_args.args[0])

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
