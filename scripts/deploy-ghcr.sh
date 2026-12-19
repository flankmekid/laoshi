#!/usr/bin/env bash
# From a checkout of the desired release, after applying its SQL migrations.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# -gt 1 || ( $# -eq 1 && $1 != --check ) ]]; then
    echo "Usage: bash scripts/deploy-ghcr.sh [--check]" >&2
    exit 2
fi

LAOSHI_TAG=$(git rev-parse --verify HEAD)
export LAOSHI_TAG
compose=(docker compose --parallel 1 -f docker-compose.yml -f compose.ghcr.yaml)
echo "Laoshi release $LAOSHI_TAG"
# Check the merged project without printing credentials from .env.
"${compose[@]}" config --format json | python3 -c '
import json, os, sys
project = json.load(sys.stdin)
services = project["services"]
tts_image = services["prewarm"]["environment"]["LAOSHI_TTS_IMAGE"]
if tts_image not in ("tts", "tts-edge"):
    sys.exit("LAOSHI_TTS_IMAGE must be tts or tts-edge")
if project["name"] != "laoshi":
    sys.exit("Unexpected Compose project. Check COMPOSE_PROJECT_NAME.")
for name in ("api", "prewarm", "web", "stt", "tts"):
    service = services[name]
    image = "api" if name == "prewarm" else name
    if name == "tts":
        image = tts_image
    expected = "ghcr.io/flankmekid/laoshi-" + image + ":" + os.environ["LAOSHI_TAG"]
    if service.get("build") or service.get("image") != expected:
        sys.exit("Unexpected image or build for " + name)
    print(name, expected)
'
if [[ ${1:-} == --check ]]; then exit 0; fi

# Fail before touching running containers if any image is missing or private.
# The API image also supplies prewarm. Serial pulls limit pressure on the HDD.
"${compose[@]}" pull api web stt tts
"${compose[@]}" up -d --no-build --pull never --wait --wait-timeout 1200 api web stt tts
"${compose[@]}" up -d --no-build --pull never --no-deps prewarm
"${compose[@]}" ps -a
curl -fsS --max-time 30 http://127.0.0.1:3100/api/health
echo
