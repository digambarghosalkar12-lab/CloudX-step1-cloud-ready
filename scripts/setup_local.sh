#!/usr/bin/env bash
set -euo pipefail

command -v docker >/dev/null || { echo "Docker is required: https://docs.docker.com/get-docker/"; exit 1; }

if [[ ! -f .env ]]; then
  cp .env.example .env
  token="$(openssl rand -hex 24)"
  sed -i.bak "s/replace-with-a-long-random-token/$token/" .env
  rm -f .env.bak
  echo "Created .env with a random maintainer token."
fi

docker compose up -d --build
echo "CloudX is starting. The first model download can take several minutes."
echo "API:        http://127.0.0.1:8000"
echo "Maintainer: http://127.0.0.1:8000/admin"
echo "Check:      docker compose ps"
