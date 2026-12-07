#!/bin/sh
# Usage: ./list-moments.sh CONVERSATION_ID
set -eu
cd "$(dirname "$0")"
. ./lib.sh

# 100 is the largest page. For the next one, add cursor= with .page_info.end_cursor.
moments=$(api GET "/conversations/$1/moments?limit=100")
printf '%s\n' "$moments" | jq '.items[] | {kind, title, text, at, confidence, settled_ms}'
