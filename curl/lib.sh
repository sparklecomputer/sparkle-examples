# Sourced by the other scripts, from this folder.
# shellcheck shell=sh

if [ -f .env ]; then
  # shellcheck source=/dev/null
  . ./.env
fi
: "${SPARKLE_API_KEY:?copy .env.example to .env and set it there}"
: "${SPARKLE_BASE_URL:=https://api.sparkle.ai/public/v1}"

# api METHOD PATH [curl options]: prints the response, or sends an error response to stderr and fails.
# The timeout is above the 90 seconds an evaluation can take.
api() {
  method=$1
  path=$2
  shift 2
  if response=$(curl --silent --show-error --fail-with-body --max-time 100 \
    --request "$method" "$SPARKLE_BASE_URL$path" \
    --header "X-API-Key: $SPARKLE_API_KEY" \
    --header "Idempotency-Key: $(uuidgen)" \
    --header "Content-Type: application/json" \
    "$@"); then
    printf '%s' "$response"
  else
    printf '%s\n' "$response" >&2
    return 1
  fi
}
