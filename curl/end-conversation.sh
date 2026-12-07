#!/bin/sh
# Usage: ./end-conversation.sh CONVERSATION_ID
set -eu
cd "$(dirname "$0")"
. ./lib.sh

ended=$(api POST "/conversations/$1/end")
printf '%s\n' "$ended" | jq '{id, status}'
