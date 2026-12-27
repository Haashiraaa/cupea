#!/usr/bin/env bash
# The short way to update a server. Lives in root's home folder: ~/deploy.sh X.Y.Z
# It runs the update.sh of the release you name, so this file never has to change.
set -euo pipefail
version="${1:?usage: ~/deploy.sh X.Y.Z   (a release, never a branch)}"
tag="cupea-v${version#v}"
in_cupea() { runuser -u cupea -- git -C /home/cupea/cupea "$@"; }
in_cupea fetch --tags --quiet
script="$(in_cupea show "$tag:deploy/update.sh")" || { echo "there is no release $tag" >&2; exit 1; }
exec bash -c "$script" update.sh "$version"
