"""D3 seed checks. Set RW_D3_MYSQL=1 and local MySQL client settings to opt in.

Creates fresh rentwise_content_test_d3_* schemas on loopback. Prints and retains
each schema for inspection. No database name is accepted from the caller.
"""
import os
import re
import unittest
from uuid import uuid4

from init_databases import SQL, mysql, schema_names


def read(path):
    return (SQL / path).read_text(encoding="utf-8")


def snapshot(db):
    # SELECT * covers every published column, including free text and checked_at.
    return {table: mysql("SELECT * FROM " + table + " ORDER BY id", db).splitlines()
            for table in ("city", "metric", "source", "city_metric_value")}


@unittest.skipUnless(os.getenv("RW_D3_MYSQL") == "1", "opt in for fresh local Content databases only")
class CompareD3MySQLTest(unittest.TestCase):
    def new_db(self, label):
        self.assertIn(os.getenv("MYSQL_HOST", "127.0.0.1"), ("127.0.0.1", "localhost", "::1"))
        db = schema_names(f"d3_{label}_{uuid4().hex[:12]}")["content"]
        self.assertFalse(mysql(f"SELECT schema_name FROM information_schema.schemata WHERE schema_name='{db}'"))
        mysql(f"CREATE DATABASE `{db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print("Retained isolated schema:", db, flush=True)
        self.assertEqual(mysql("SELECT DATABASE()", db), db)
        mysql(read("fresh/content.sql"), db)
        mysql(read("compare-households-2025.sql"), db)
        return db

    def test_fresh_upgrade_replay_and_conflicts(self):
        accepted = self.new_db("accepted")
        old = snapshot(accepted)
        self.assertEqual([len(old[t]) for t in old], [8, 6, 12, 15])
        version = mysql("SELECT * FROM rentwise_schema_history ORDER BY version", accepted)
        d3 = read("compare-households-2025-d3.sql")
        mysql(d3, accepted)
        new = snapshot(accepted)
        for table in ("city", "metric"):
            self.assertEqual(new[table], old[table])
        for table in ("source", "city_metric_value"):
            self.assertTrue(set(old[table]) <= set(new[table]), "original row changed in " + table)
        self.assertEqual(mysql("SELECT * FROM rentwise_schema_history ORDER BY version", accepted), version)
        extra = len(new["city_metric_value"]) - 15
        self.assertEqual(extra, 8)
        self.assertEqual(len(new["source"]), 17)
        self.assertEqual(mysql("SELECT COUNT(*),COUNT(numeric_value),COUNT(text_value) FROM city_metric_value",
                               accepted), f"{15+extra}\t{6+extra}\t9")
        mysql(d3, accepted)
        self.assertEqual(snapshot(accepted), new, "identical replay changed a row")
        print(f"Verified original 15 observations, {extra} additions, identical replay", flush=True)

        # One real new numeric observation and its source supply the ID/slug
        # mapping. These IDs are never assumed to be city/metric row numbers.
        result = mysql("SELECT v.id,v.source_id FROM city_metric_value v JOIN city c ON c.id=v.city_id "
                       "JOIN metric m ON m.id=v.metric_id WHERE c.slug='guangzhou' AND m.code='cost'", accepted)
        obs, source = map(int, result.split("\t"))
        for name in ("wrong_source", "source_alias", "wrong_value", "wrong_key", "wrong_pair", "rollback"):
            with self.subTest(name=name):
                db = self.new_db(name)
                batch = d3
                if name == "wrong_source":
                    mysql(f"INSERT INTO source SELECT * FROM `{accepted}`.source WHERE id={source}; "
                          f"UPDATE source SET url='https://example.invalid/d3-fixture' WHERE id={source}", db)
                elif name == "source_alias":
                    mysql(f"INSERT INTO source SELECT 909902,title,url,checked_at FROM `{accepted}`.source "
                          f"WHERE id={source}", db)
                elif name == "rollback":
                    # Inject a failure into this in-memory test copy, after
                    # source writes but before observations. Leave no trigger.
                    source_write = re.search(r"(?im)^INSERT\s+INTO\s+source\b", d3)
                    observation_write = re.search(r"(?im)^INSERT\s+INTO\s+city_metric_value\b", d3)
                    self.assertIsNotNone(source_write)
                    self.assertIsNotNone(observation_write)
                    self.assertLess(source_write.start(), observation_write.start())
                    pos = observation_write.start()
                    batch = d3[:pos] + "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='D3 rollback fixture';\n" + d3[pos:]
                else:
                    mysql(f"INSERT INTO source SELECT * FROM `{accepted}`.source WHERE id={source}; "
                          f"INSERT INTO city_metric_value SELECT * FROM `{accepted}`.city_metric_value WHERE id={obs}", db)
                    if name == "wrong_value":
                        mysql(f"UPDATE city_metric_value SET numeric_value=numeric_value+1 WHERE id={obs}", db)
                    elif name == "wrong_key":
                        # Same city/metric and value, different observation ID.
                        mysql(f"UPDATE city_metric_value SET id=909901 WHERE id={obs}", db)
                    else:
                        # Same planned observation ID, assigned to a different metric.
                        mysql(f"UPDATE city_metric_value SET metric_id=(SELECT id FROM metric WHERE code='transport') "
                              f"WHERE id={obs}", db)
                before = snapshot(db)
                expected = ("D3 rollback fixture" if name == "rollback" else "ck_d3_source_conflict"
                            if name in ("wrong_source", "source_alias") else "ck_d3_observation_conflict")
                with self.assertRaisesRegex(RuntimeError, expected) as caught:
                    mysql(batch, db)
                self.assertEqual(snapshot(db), before, "rejected import changed persisted rows")
                print(f"{name}: {str(caught.exception).splitlines()[0]}; all rows unchanged", flush=True)


if __name__ == "__main__":
    unittest.main()
