#!/bin/sh
# Usage: ./send-turns.sh CONVERSATION_ID
set -eu
cd "$(dirname "$0")"
. ./lib.sh

jq '{turns: .}' turns.json | api POST "/conversations/$1/turns" --data @-
