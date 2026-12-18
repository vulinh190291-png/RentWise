"""Read-only release compatibility gate for the supported v0.4 three-schema installation."""
import argparse
import subprocess
from pathlib import Path

from database_recovery import Client
from init_databases import schema_names
from upgrade_learning_cases_d1 import FINAL, fingerprint

TARGETS = {
    'training': {
        'schema versions': ("SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history", "2,3,4"),
        'approved training inputs': ("SELECT COUNT(*),SUM(active),SUM(diagnosis_eligible),"
            "SUM(id BETWEEN 1 AND 10 AND active AND diagnosis_eligible),"
            "SUM(id BETWEEN 1001 AND 1030 AND active AND NOT diagnosis_eligible),"
            "(SELECT COUNT(*) FROM learning_card) FROM training_case", '40\t40\t10\t10\t30\t5'),
        'approved D1 text and eligibility': ('SELECT ' + fingerprint('training_case'), FINAL),
        'personal workspace tables': ("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() "
            "AND engine='InnoDB' AND table_name IN ('personal_favorite','personal_reading','personal_preference','personal_compare')", "4"),
    },
    'profile': {
        'schema versions': ("SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history", "1"),
    },
    'content': {
        'schema versions': ("SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history", "1"),
        'D3 coverage': ("SELECT (SELECT COUNT(*) FROM city),(SELECT COUNT(*) FROM metric),"
            "COUNT(*),COUNT(numeric_value),COUNT(text_value),"
            "COUNT(DISTINCT IF(metric_id=5 AND numeric_value IS NOT NULL,city_id,NULL)),"
            "COUNT(DISTINCT IF(metric_id=3 AND numeric_value IS NOT NULL,city_id,NULL)),"
            "SUM(metric_id=3 AND numeric_value IS NOT NULL AND city_id IN "
            "(SELECT id FROM city WHERE slug IN ('huangshan','harbin'))) FROM city_metric_value",
            '8\t6\t23\t14\t9\t8\t6\t0'),
    },
}


def check(suffix, query):
    schemas = schema_names(suffix)
    for role, rules in TARGETS.items():
        for name, (sql, expected) in rules.items():
            observed = query('SET SESSION group_concat_max_len=8192; START TRANSACTION READ ONLY; '
                             + sql + '; COMMIT;', schemas[role])
            if observed != expected:
                raise ValueError(role + ' / ' + name + ' differs; stop for version review')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--suffix', required=True)
    p.add_argument('--project')
    p.add_argument('--env-file', type=Path)
    args = p.parse_args()
    try:
        check(args.suffix, Client(args).query)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(1, f'Preflight stopped: {exc}\n')
    print('Compatible v0.4 version/content gates passed (read-only).')
