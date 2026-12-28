#!/usr/bin/env bash
# One Trello REST request, no retries. Prints the response body only for a confirmed HTTP 2xx.
# Credentials come from the environment or, when missing, from the repository-root .env
# (read as data, never executed) and reach curl only through its stdin config.
set -u

if [ "$#" -lt 2 ]; then
  echo 'Usage: bash request.sh METHOD /1-relative-path [curl data options]' >&2
  exit 2
fi
method=$1
route=$2
shift 2
case "$route" in
  /*) ;;
  *) echo 'The Trello route must start with /.' >&2; exit 2 ;;
esac

read_env_value() {
  # Prints the last NAME=value assignment from the file, without quotes or an export prefix.
  sed -n -E "s/^[[:space:]]*(export[[:space:]]+)?$1[[:space:]]*=[[:space:]]*//p" "$2" | tail -n 1 |
    sed -E 's/[[:space:]]+$//; s/^"(.*)"$/\1/; s/^'"'"'(.*)'"'"'$/\1/'
}

key=${TRELLO_API_KEY:-}
token=${TRELLO_TOKEN:-}
if [ -z "$key" ] || [ -z "$token" ]; then
  root=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
  if [ -f "$root/.env" ]; then
    [ -n "$key" ] || key=$(read_env_value TRELLO_API_KEY "$root/.env")
    [ -n "$token" ] || token=$(read_env_value TRELLO_TOKEN "$root/.env")
  fi
fi
if [ -z "$key" ] || [ -z "$token" ]; then
  echo 'TRELLO_API_KEY and TRELLO_TOKEN are missing from the environment and the repository-root .env.' >&2
  exit 2
fi

escape_config() {
  local value=$1
  value=${value//\\/\\\\}
  value=${value//\"/\\\"}
  value=${value//$'\n'/}
  value=${value//$'\r'/}
  printf '%s' "$value"
}
header="Authorization: OAuth oauth_consumer_key=\"$key\", oauth_token=\"$token\""

# For GET, --get moves --data-urlencode values into the query string instead of a body.
query_mode=()
[ "$method" = GET ] && query_mode=(--get)

response_file=$(mktemp) || exit 1
trap 'rm -f "$response_file"' EXIT
# --disable must stay first so user curl configuration cannot change the request.
# Default timeouts precede "$@" so callers can override them when needed.
http_status=$(printf 'header = "%s"\n' "$(escape_config "$header")" |
  curl --disable --config - --silent --retry 0 --connect-timeout 10 --max-time 30 \
    --request "$method" ${query_mode[@]+"${query_mode[@]}"} \
    --output "$response_file" --write-out '%{http_code}' "$@" "https://api.trello.com/1${route}")
curl_status=$?
if [ "$curl_status" -ne 0 ]; then
  printf 'Trello response unavailable: curl=%s HTTP=%s. Outcome NOT_PROVEN; reconcile a write before retrying.\n' \
    "$curl_status" "$http_status" >&2
  exit "$curl_status"
fi
case "$http_status" in
  2[0-9][0-9]) cat "$response_file" ;;
  *)
    printf 'Trello HTTP=%s; request not confirmed. ' "$http_status" >&2
    excerpt=$(tr '\r\n' '  ' < "$response_file")
    [ -n "$key" ] && excerpt=${excerpt//"$key"/[REDACTED]}
    [ -n "$token" ] && excerpt=${excerpt//"$token"/[REDACTED]}
    excerpt=${excerpt:0:300}
    printf '%s\n' "$excerpt" >&2
    exit 22
    ;;
esac
