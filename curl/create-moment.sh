#!/bin/sh
# Usage: ./create-moment.sh
# Saves the custom moment in moment.json as a draft, which runs on no conversation until it is live.
set -eu
cd "$(dirname "$0")"
. ./lib.sh

# Names are unique in an organization, so a second run prints the custom moment the first one made.
list=$(api GET "/moments?limit=100")
moment=$(printf '%s\n' "$list" |
  jq --slurpfile new moment.json '.items[] | select(.name == $new[0].name)')
if [ -z "$moment" ]; then
  moment=$(api POST /moments --data @moment.json)
fi
printf '%s\n' "$moment" | jq '{id, name, status, version}'
