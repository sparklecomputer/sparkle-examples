#!/bin/sh
# Usage: ./create-conversation.sh [title]
# Prints the new conversation's id.
set -eu
cd "$(dirname "$0")"
. ./lib.sh

created=$(jq -n --arg title "${1:-Pricing call}" '{title: $title}' |
  api POST /conversations --data @-)
printf '%s\n' "$created" | jq -r .conversation.id
