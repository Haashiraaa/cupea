#!/usr/bin/env bash
# Builds the signed Android app and checks its signature. release.yml runs it with the real key, and
# ci.yml with a throwaway one, so what a release does has always been tried before.
#
#   android_release.sh VERSION OUT.apk
#
# Needs: the screens already copied in (npx cap sync android), CUPEA_KEY_FILE, CUPEA_KEY_PASSWORD, ANDROID_HOME.
set -euo pipefail
version="$1"
out="$2"
cd "$(dirname "$0")/../../frontend/android"

./gradlew --no-daemon assembleRelease -PcupeaVersion="$version"
apk=app/build/outputs/apk/release/app-release.apk

# a runner has several versions of the tools; any recent one will do, so take the newest
tools="$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -n 1)"
"$tools/apksigner" verify --print-certs "$apk"
about="$("$tools/aapt" dump badging "$apk")"
grep -m 1 "versionName='$version'" <<<"$about"
cp "$apk" "$out"
