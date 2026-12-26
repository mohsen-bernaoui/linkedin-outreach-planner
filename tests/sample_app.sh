#!/bin/sh
# A second copy of the app on http://localhost:8001 filled with made-up people, to try things
# and to run the browser tests. Your database is not touched. Start again to reset it.
#   start: sh tests/sample_app.sh        stop: docker stop outreach-sample
set -e
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
ROOT=$(pwd -W 2>/dev/null || pwd)
PW=$(grep ^POSTGRES_PASSWORD .env | cut -d= -f2)

docker compose up -d --wait db
docker stop outreach-sample >/dev/null 2>&1 || true
while docker inspect outreach-sample >/dev/null 2>&1; do sleep 1; done
# Made here first: on Linux a folder created by a container belongs to root.
rm -rf output/sample
mkdir -p output/sample/docs
docker compose run --rm -T --no-deps -v "$ROOT/tests:/app/tests:ro" --entrypoint python app tests/sample_data.py /app/output/sample
docker compose exec -T db psql -q -U outreach -d outreach \
  -c "DROP DATABASE IF EXISTS outreach_sample WITH (FORCE)" -c "CREATE DATABASE outreach_sample"
docker compose run -d --rm --no-deps --name outreach-sample -p 127.0.0.1:8001:8000 \
  -v "$ROOT/output/sample:/sample" -v "$ROOT/docs:/sample/docs:ro" \
  -e OUTREACH_ROOT=/sample -e DATABASE_URL="postgresql+psycopg://outreach:$PW@db/outreach_sample" app serve >/dev/null
until curl -sf http://127.0.0.1:8001/api/today >/dev/null; do sleep 1; done
curl -sf -X POST -H "x-app: outreach" http://127.0.0.1:8001/api/data/import >/dev/null
while curl -s http://127.0.0.1:8001/api/tasks | grep -q '"running"'; do sleep 1; done
echo "Sample app ready: http://localhost:8001 (files in output/sample)"
