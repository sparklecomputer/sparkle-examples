#!/bin/sh
# Usage: ./stream.sh CONVERSATION_ID
# Prints the conversation's moments, those already detected first, until it has ended.
set -eu
cd "$(dirname "$0")"
. ./lib.sh

# The API keeps the stream open after conversation.ended, so the reader gets curl's pid to stop it.
{
  curl --silent --show-error --fail --no-buffer "$SPARKLE_BASE_URL/conversations/$1/stream" \
    --header "X-API-Key: $SPARKLE_API_KEY" &
  echo "$!"
} | {
  read -r pid
  trap 'kill "$pid" 2>/dev/null' EXIT INT TERM
  while IFS= read -r line; do
    case $line in
      'event: '*) type=${line#event: } ;;
      'data: '*)
        printf '%s\n' "${line#data: }" | jq -r '
          if .type == "moment.detected"
          then .data | "\(.kind)  \(.speaker.name): \(.text)"
          else .type
          end'
        if [ "$type" = conversation.ended ]; then exit 0; fi
        ;;
    esac
  done
  echo "the stream closed before the conversation ended" >&2
  exit 1
}
