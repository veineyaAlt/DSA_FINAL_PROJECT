#!/usr/bin/env bash
# Резервная копия БД Secret Santa (безопасный онлайн-снапшот SQLite .backup).
# Крон: 0 4 * * *  /srv/santa/deploy/backup.sh
set -euo pipefail

DB="${SANTADB:-/srv/santa/data/santa.db}"
DIR="${BACKUP_DIR:-/srv/backup}"
KEEP="${KEEP_DAYS:-14}"

mkdir -p "$DIR"
FILE="$DIR/santa-$(date +%F_%H%M).db"
sqlite3 "$DB" ".backup '$FILE'"

# сухая проверка целостности копии
if ! sqlite3 "$FILE" "PRAGMA integrity_check;" | grep -q "^ok$"; then
    echo "backup FAILED integrity check: $FILE" >&2
    exit 1
fi
gzip -9 "$FILE"
echo "backup OK: $FILE.gz"

# ретеншн: удалить копии старше KEEP дней
find "$DIR" -name 'santa-*.db.gz' -mtime "+$KEEP" -delete
