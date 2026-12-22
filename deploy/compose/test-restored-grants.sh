#!/usr/bin/env bash
# Fake mysql client only. Verify the restricted grant statements without database changes.
set -euo pipefail
cd "$(dirname "$0")"
sandbox=$(mktemp -d)
cleanup() { rm -f -- "$sandbox/mysql" "$sandbox/observed" "$sandbox/expected"; rmdir -- "$sandbox"; }
trap cleanup EXIT
export CAPTURE="$sandbox/observed" PATH="$sandbox:$PATH"
export MYSQL_ROOT_PASSWORD=fixture_rw
for k in RW_TRAINING_PASSWORD RW_PROFILE_PASSWORD RW_CONTENT_PASSWORD; do
  printf -v "$k" '%064d' 0
  export "$k"
done
cat > "$sandbox/mysql" <<'MOCK'
#!/usr/bin/env bash
set -eu
case "${*: -1}" in
  *@@GLOBAL.partial_revokes*) echo 0;;
  *GROUP_CONCAT*rentwise_training_test_*) echo "${LEARNING_VERSION:-2,3,4,5}";;
  *GROUP_CONCAT*rentwise_profile_test_*) echo "${PROFILE_VERSION:-1,2}";;
  *GROUP_CONCAT*) echo 1;;
  *undo_log*) echo "${UNDO_COUNT:-0}";;
  *mysql.user*) echo "${EXISTS:-0}";;
  *"SELECT 1 FROM"*) echo 1;;
  *"SHOW GRANTS"*) :;;
  --skip-column-names) sed -n '/^GRANT /p' >> "$CAPTURE";;
  *) echo 'Unexpected mysql call.' >&2; exit 1;;
esac
MOCK
chmod +x "$sandbox/mysql"
suffix=restore_20261208
tag=$(printf '%s' "$suffix" | sha256sum)
tag=${tag:0:16}
if EXISTS=1 bash authorize-restored.sh "$suffix" >/dev/null 2>&1; then exit 1; fi
if LEARNING_VERSION=2,3,4 bash authorize-restored.sh "$suffix" >/dev/null 2>&1; then exit 1; fi
if PROFILE_VERSION=1 bash authorize-restored.sh "$suffix" >/dev/null 2>&1; then exit 1; fi
if UNDO_COUNT=1 bash authorize-restored.sh "$suffix" >/dev/null 2>&1; then exit 1; fi
[[ ! -e "$CAPTURE" ]]
bash authorize-restored.sh "$suffix" >/dev/null
for spec in 'training t SELECT,INSERT,UPDATE,DELETE' 'profile p SELECT,INSERT,UPDATE,DELETE' 'content c SELECT'; do
  read -r role code privileges <<< "$spec"
  printf "GRANT %s ON \`rentwise\\\\_%s\\\\_test\\\\_restore\\\\_20261208\`.* TO 'rw_r_%s_%s'@'%%';\n" "$privileges" "$role" "$code" "$tag"
done > "$sandbox/expected"
diff -u "$sandbox/expected" "$CAPTURE"
echo 'Isolated grant command fixture passed (no MySQL).'
