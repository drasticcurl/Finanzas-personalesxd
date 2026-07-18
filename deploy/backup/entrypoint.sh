#!/bin/sh
# Configura el cron con la cadencia indicada y deja corriendo el daemon.
set -eu

: "${BACKUP_CRON:=0 3 * * *}"
: "${TZ:=Europe/Lisbon}"

# Exponer las variables al entorno de cron.
printenv | grep -E '^(PGHOST|POSTGRES_|BACKUP_)' > /etc/environment

CRON_FILE="/etc/crontabs/root"
echo "$BACKUP_CRON . /etc/environment; /usr/local/bin/backup.sh >> /backups/backup.log 2>&1" > "$CRON_FILE"

echo "[backup] Cron configurado: $BACKUP_CRON (TZ=$TZ)"
echo "[backup] Ejecutando un backup inicial ..."
/usr/local/bin/backup.sh >> /backups/backup.log 2>&1 || echo "[backup] Backup inicial falló (¿DB lista?), se reintentará por cron."

# Daemon de cron en primer plano.
exec crond -f -l 8
