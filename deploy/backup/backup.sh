#!/bin/sh
# Backup diario de la base de datos con rotación por retención.
set -eu

: "${PGHOST:=db}"
: "${POSTGRES_USER:?falta POSTGRES_USER}"
: "${POSTGRES_PASSWORD:?falta POSTGRES_PASSWORD}"
: "${POSTGRES_DB:?falta POSTGRES_DB}"
: "${BACKUP_RETENTION_DAYS:=7}"

export PGPASSWORD="$POSTGRES_PASSWORD"

BACKUP_DIR="/backups"
mkdir -p "$BACKUP_DIR"

STAMP="$(date +%Y%m%d_%H%M)"
FILE="$BACKUP_DIR/finanzas_${STAMP}.sql.gz"

echo "[backup] Generando $FILE ..."
pg_dump -h "$PGHOST" -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > "$FILE"
echo "[backup] Listo: $(du -h "$FILE" | cut -f1)"

# Retención: elimina backups con más de N días de antigüedad.
echo "[backup] Aplicando retención de ${BACKUP_RETENTION_DAYS} días ..."
find "$BACKUP_DIR" -name 'finanzas_*.sql.gz' -type f -mtime "+${BACKUP_RETENTION_DAYS}" -print -delete || true
echo "[backup] Backups actuales:"
ls -1 "$BACKUP_DIR" || true
