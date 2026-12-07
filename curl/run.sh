#!/bin/sh
# Usage: ./run.sh
# Runs every script here in order.
set -eu
cd "$(dirname "$0")"

id=$(./create-conversation.sh)
echo "conversation $id"
./send-turns.sh "$id"
./end-conversation.sh "$id"

# The stream starts with the moments already detected, so opening it last misses none.
echo "stream"
./stream.sh "$id"

echo "moments"
./list-moments.sh "$id"

echo "evaluate a custom moment"
./evaluate-moment.sh

echo "create it"
./create-moment.sh
