"""Read-only release compatibility gate for the supported v0.4 three-schema installation."""
import argparse
import subprocess
from pathlib import Path

from database_recovery import Client
from init_databases import schema_names
from upgrade_learning_cases_d1 import FINAL, fingerprint

AT_LAYOUT = (
    "SELECT (SELECT GROUP_CONCAT(column_name ORDER BY ordinal_position) FROM information_schema.columns "
    "WHERE table_schema=DATABASE() AND table_name='undo_log'),"
    "(SELECT GROUP_CONCAT(column_name ORDER BY seq_in_index) FROM information_schema.statistics "
    "WHERE table_schema=DATABASE() AND table_name='undo_log' AND index_name='ux_undo_log' AND non_unique=0)",
    "branch_id,xid,context,rollback_info,log_status,log_created,log_modified\txid,branch_id",
)

TARGETS = {
    'training': {
        'schema versions': ("SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history", "2,3,4,5"),
        'approved training inputs': ("SELECT COUNT(*),SUM(active),SUM(diagnosis_eligible),"
            "SUM(id BETWEEN 1 AND 10 AND active AND diagnosis_eligible),"
            "SUM(id BETWEEN 1001 AND 1030 AND active AND NOT diagnosis_eligible),"
            "(SELECT COUNT(*) FROM learning_card) FROM training_case", '40\t40\t10\t10\t30\t5'),
        'approved D1 text and eligibility': ('SELECT ' + fingerprint('training_case'), FINAL),
        'personal workspace tables': ("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() "
            "AND engine='InnoDB' AND table_name IN ('personal_favorite','personal_reading','personal_preference','personal_compare')", "4"),
        'assessment report binding': ("SELECT GROUP_CONCAT(CONCAT(column_name,'=',referenced_column_name) "
            "ORDER BY ordinal_position) FROM information_schema.key_column_usage WHERE table_schema=DATABASE() "
            "AND table_name='assessment_report' AND referenced_table_schema=DATABASE() "
            "AND referenced_table_name='diagnosis_session' AND constraint_name='fk_report_session_version'",
            "session_id=id,user_id=user_id,profile_revision=assessment_revision"),
        'AT undo layout': AT_LAYOUT,
    },
    'profile': {
        'schema versions': ("SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history", "1,2"),
        'assessment snapshot': ("SELECT GROUP_CONCAT(column_name ORDER BY ordinal_position) "
            "FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='assessment_snapshot'",
            "session_id,user_id,profile_revision,topics_json"),
        'AT undo layout': AT_LAYOUT,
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
