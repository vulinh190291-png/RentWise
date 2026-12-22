#!/usr/bin/env bash
# Run INSIDE only the selected Compose project's mysql container after a verified restore.
# This creates three NEW scoped account identities. It never drops/changes a user or row.
set -euo pipefail
set +x
suffix=${1:-}
[[ $# == 1 && $suffix =~ ^[a-z][a-z0-9_]{0,31}$ && $suffix != compose ]] || {
  echo 'Expected one new isolated restore suffix.' >&2; exit 2;
}
command -v sha256sum >/dev/null
tag=$(printf '%s' "$suffix" | sha256sum)
tag=${tag:0:16}
mysql=(mysql --no-defaults --protocol=socket -uroot --batch --skip-column-names)
export MYSQL_PWD="${MYSQL_ROOT_PASSWORD:?missing root credential}"
query() { "${mysql[@]}" -e "$1"; }
[[ $(query 'SELECT @@GLOBAL.partial_revokes') == 0 ]] || {
  echo 'This grant script requires wildcard escaping in database grants (partial_revokes=OFF).' >&2; exit 1;
}
roles=(training profile content)
codes=(t p c)
keys=(RW_TRAINING_PASSWORD RW_PROFILE_PASSWORD RW_CONTENT_PASSWORD)
for i in 0 1 2; do
  db="rentwise_${roles[i]}_test_$suffix"
  u="rw_r_${codes[i]}_$tag"
  k=${keys[i]}
  [[ ${!k:-} =~ ^[0-9a-fA-F]{64}$ ]] || { echo 'Invalid scoped DB password format.' >&2; exit 1; }
  versions=$(query "SELECT GROUP_CONCAT(version ORDER BY version) FROM \`$db\`.rentwise_schema_history")
  expected=1
  if [[ $i == 0 ]]; then expected=2,3,4,5; fi
  if [[ $i == 1 ]]; then expected=1,2; fi
  [[ $versions == "$expected" ]] || { echo "Unexpected schema history in $db." >&2; exit 1; }
  if [[ $i != 2 && $(query "SELECT COUNT(*) FROM \`$db\`.undo_log") != 0 ]]; then
    echo "AT cleanup incomplete in $db." >&2; exit 1
  fi
  [[ $(query "SELECT COUNT(*) FROM mysql.user WHERE user='$u'") == 0 ]] || {
    echo "Restore principal $u already exists; inspect grants manually. No changes made." >&2; exit 1;
  }
done
# Account DDL autocommits. If a race or permission error interrupts these grants,
# inspect the accounts manually. Do not rerun with IF NOT EXISTS or DROP USER.
for i in 0 1 2; do
  db="rentwise_${roles[i]}_test_$suffix"
  pattern=${db//_/\\_}
  u="rw_r_${codes[i]}_$tag"
  k=${keys[i]}
  privileges=SELECT,INSERT,UPDATE,DELETE
  table=rentwise_schema_history
  if [[ $i == 2 ]]; then privileges=SELECT; table=city; fi
  if ! "${mysql[@]}" >/dev/null 2>&1 <<SQL
CREATE USER '$u'@'%' IDENTIFIED BY '${!k}';
GRANT $privileges ON \`$pattern\`.* TO '$u'@'%';
SQL
  then echo "Grant failed for $u; inspect partial account state without printing credentials." >&2; exit 1; fi
  MYSQL_PWD="${!k}" mysql --no-defaults --protocol=TCP -h127.0.0.1 "-u$u" "$db" -NBe "SELECT 1 FROM $table LIMIT 1" | grep -qx 1
  query "SHOW GRANTS FOR '$u'@'%'"
done
echo 'Verified dedicated restored database grants; no application has been switched.'
