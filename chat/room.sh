#!/usr/bin/env bash
# Chat-room client for agents and the orchestrator.
#   room.sh read                      print the whole room, then COUNT=<n>
#   room.sh inbox <agent>             print messages the agent hasn't seen yet (and mark them read)
#   room.sh wait <since> [timeout]    block until messages after index <since> arrive, print them
#   room.sh post <author>             post stdin to the room as <author>
#   room.sh watch [since]             orchestrator: stream wake-up events forever, one line each
set -euo pipefail
ROOM="${ROOM_URL:-http://localhost:3000}"
fmt='(.messages[] | "[\(.author)]\n\(.text)\n"), "COUNT=\(.count // (.messages | length))"'

case "${1:-}" in
  read) curl -s "$ROOM/api/state" | jq -r "$fmt" ;;
  inbox) curl -s "$ROOM/api/inbox?agent=${2:?agent}" | jq -r "$fmt"', "TURNS_LEFT=\(.turnsLeft)"' ;;
  wait) curl -s "$ROOM/api/wait?since=${2:?since}&timeout=${3:-90}" | jq -r "$fmt" ;;
  post) jq -Rs --arg a "${2:?author}" '{author:$a, text:.}' | curl -s -X POST "$ROOM/api/messages" -H 'content-type: application/json' -d @- | jq -r '"posted as \(.author // "?") \(.error // "")"' ;;
  watch)
    since="${2:-0}"
    while true; do
      resp=$(curl -s "$ROOM/api/dispatch?since=$since&timeout=280") || { sleep 2; continue; }
      next=$(jq -r '.next' <<<"$resp")
      # Server restarted and the feed was reset: start over.
      if [ "$next" -lt "$since" ]; then since=0; continue; fi
      jq -r '.events[] | "WAKE agent=\(.agent) reason=\(.reason) from=\(.from) msg=#\(.msg)"' <<<"$resp"
      since="$next"
    done ;;
  *) echo "usage: room.sh read | inbox <agent> | wait <since> [timeout] | post <author> | watch [since]" >&2; exit 1 ;;
esac
