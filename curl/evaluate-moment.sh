#!/bin/sh
# Usage: ./evaluate-moment.sh
# Tests the custom moment in moment.json on turns.json without saving it. It should fire on t4 only.
set -eu
cd "$(dirname "$0")"
. ./lib.sh

result=$(jq -n --slurpfile definition moment.json --slurpfile turns turns.json \
  '{definition: $definition[0], turns: $turns[0], expected: ["t4"]}' |
  api POST /moments/evaluate --data @-)
printf '%s\n' "$result" | jq '{hits, expected, false_fires, misses, fires, near_misses, suggestion}'
