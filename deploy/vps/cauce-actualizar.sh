#!/usr/bin/env bash
# /usr/local/bin/cauce-actualizar: trae la rama, instala dependencias, reinicia la API y espera /health.
# Uso: cauce-actualizar [rama]   (sin rama, actualiza la rama que ya está desplegada)
set -euo pipefail

APP=/opt/cauce/app
git_cauce() { sudo -u cauce git -C "$APP" "$@"; }

RAMA="${1:-$(git_cauce rev-parse --abbrev-ref HEAD)}"
git_cauce fetch --prune origin
git_cauce checkout -B "$RAMA" "origin/$RAMA"
(cd "$APP" && sudo -u cauce -H uv sync --frozen --no-dev --package api)
systemctl restart cauce-api

for _ in $(seq 1 45); do
  if curl -fsS http://127.0.0.1:8001/health >/dev/null 2>&1; then
    echo "OK ($RAMA): $(git_cauce log --oneline -1)"
    exit 0
  fi
  sleep 2
done
echo "La API no responde. Revisa: journalctl -u cauce-api -n 80" >&2
exit 1
