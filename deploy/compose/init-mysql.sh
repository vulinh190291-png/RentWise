#!/bin/bash
# Executed only by the official MySQL first-boot entrypoint on an empty data directory.
(
set -euo pipefail
export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"
mysql=(mysql --protocol=socket -uroot --default-character-set=utf8mb4 --batch --skip-column-names)
existing=$("${mysql[@]}" -e "SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name IN
 ('rentwise_training_test_compose','rentwise_profile_test_compose','rentwise_content_test_compose')")
[[ "$existing" == 0 ]] || { echo 'One or more target databases exist; refusing to initialize' >&2; exit 1; }
for key in RW_TRAINING_PASSWORD RW_PROFILE_PASSWORD RW_CONTENT_PASSWORD; do
  [[ ${!key} =~ ^[0-9a-fA-F]{64}$ ]] || { echo 'Use create-env.py for scoped database passwords' >&2; exit 1; }
done
for spec in "training learning" "profile profile" "content content"; do
  read -r domain file <<< "$spec"
  db="rentwise_${domain}_test_compose"
  "${mysql[@]}" -e "CREATE DATABASE \`$db\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
  "${mysql[@]}" "$db" < "/opt/rentwise/sql/fresh/$file.sql"
  if [[ $domain == training ]]; then
    "${mysql[@]}" "$db" < /opt/rentwise/sql/learning-approved-d1.sql
    "${mysql[@]}" --init-command="SET @rw_v004_target='$db'" "$db" < /opt/rentwise/sql/migrations/V004__personal_workspace.sql
    "${mysql[@]}" --init-command="SET @rw_archive_target='$db'" "$db" < /opt/rentwise/sql/migrations/V005__assessment_report.sql
  fi
  if [[ $domain == profile ]]; then
    "${mysql[@]}" --init-command="SET @rw_archive_target='$db'" "$db" < /opt/rentwise/sql/migrations/profile/V002__assessment_snapshot.sql
  fi
  if [[ $domain == content ]]; then
    "${mysql[@]}" "$db" < /opt/rentwise/sql/compare-households-2025.sql
    "${mysql[@]}" "$db" < /opt/rentwise/sql/compare-households-2025-d3.sql
  fi
done
# The hex-only inputs above are validated before any DDL. No DDL privileges for application users.
"${mysql[@]}" <<SQL
CREATE USER 'rw_training'@'%' IDENTIFIED BY '$RW_TRAINING_PASSWORD';
CREATE USER 'rw_profile'@'%' IDENTIFIED BY '$RW_PROFILE_PASSWORD';
CREATE USER 'rw_content'@'%' IDENTIFIED BY '$RW_CONTENT_PASSWORD';
GRANT SELECT,INSERT,UPDATE,DELETE ON \`rentwise\_training\_test\_compose\`.* TO 'rw_training'@'%';
GRANT SELECT,INSERT,UPDATE,DELETE ON \`rentwise\_profile\_test\_compose\`.* TO 'rw_profile'@'%';
GRANT SELECT ON \`rentwise\_content\_test\_compose\`.* TO 'rw_content'@'%';
SQL
)
