#!/usr/bin/env bash
# Update Cupea on a server to a release. ~/deploy.sh (deploy/deploy.sh) runs it, as root:
#
#   ~/deploy.sh 0.2.1    # an older release puts that one back
#
# It saves the database first, and says so when the API does not answer afterwards.
set -euo pipefail

main() {
  local version="${1:?usage: ~/deploy.sh X.Y.Z   (a release, never a branch)}"
  TAG="cupea-v${version#v}" # what release-please calls a release
  APP=/home/cupea/cupea
  as_cupea() { runuser -u cupea -- env HOME=/home/cupea sh -c "cd $APP && $1"; }

  as_cupea "git fetch --tags --quiet"
  as_cupea "git rev-parse -q --verify 'refs/tags/$TAG' > /dev/null" || { echo "there is no release $TAG" >&2; exit 1; }

  # keeps the last five; they hold Telegram logins, encrypted with the key in .env
  as_cupea "umask 077; mkdir -p backups && sqlite3 data/cupea.db \".backup backups/\$(date -u +%Y%m%d-%H%M%S).db\""
  as_cupea "ls -1t backups/*.db | tail -n +6 | xargs -r rm --"

  as_cupea "git checkout --quiet '$TAG' && .venv/bin/pip install --quiet -e . && .venv/bin/cupea setup database"
  if [[ -f $APP/scripts/setup/web.py ]]; then # releases before the screens do not have it
    as_cupea ".venv/bin/cupea setup web" || echo "the screens are still the old ones; run ~/deploy.sh again in a few minutes" >&2
  else
    as_cupea "rm -rf frontend/dist"
  fi
  systemctl restart cupea-api cupea-copy

  for _ in $(seq 20); do
    if curl -fsS http://127.0.0.1:8000/api/health; then
      echo
      echo "$TAG is running"
      exit 0
    fi
    sleep 2
  done
  echo "the API does not answer; look at: journalctl -u cupea-api -n 50" >&2
  exit 1
}

main "$@" # in a function, so changing this file while it runs does no harm
