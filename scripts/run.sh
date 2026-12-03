#!/bin/sh
# Uso: scripts/run.sh <rust|octane|fpm> <steady|ramp|max>
# Sobe só a variante pedida, mede o repouso, roda o k6 e grava docker stats a cada ~1 s.
set -eu
app=$1; profile=$2
cd "$(dirname "$0")/.."
out=results/$app-$profile; mkdir -p "$out"
for s in rust octane fpm; do [ "$s" = "$app" ] || docker compose --profile "$s" stop "$s" >/dev/null 2>&1 || true; done
docker compose --profile "$app" up -d "$app" >/dev/null 2>&1
until [ "$(docker run --rm --network lrbench_default curlimages/curl:latest -s -o /dev/null -w '%{http_code}' "http://$app:8000/up")" = 200 ]; do sleep 1; done
# aquecimento curto (4 requisições) e 20 s de repouso
docker run --rm --network lrbench_default curlimages/curl:latest -s -o /dev/null "http://$app:8000/api/v1/chirps?page=[1-4]"
sleep 20
docker stats --no-stream --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}}' | { grep '^lrbench-' || true; } > "$out/idle.txt"
docker stats --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}}' | perl -MTime::HiRes=time -ne 's/\e\[[0-9;]*[A-Za-z]//g; next unless /lrbench/; printf "%.1f,%s", time, $_; $|=1' > "$out/stats.csv" &
spid=$!
date -u +%s > "$out/start.txt"
docker run --rm --network lrbench_default -v "$PWD/repo/k6:/scripts:ro" -v "$PWD/$out:/out" grafana/k6:latest run --quiet --no-color \
  --summary-trend-stats 'avg,min,med,max,p(50),p(90),p(95),p(99)' --out json=/out/samples.json.gz \
  -e BASE_URL="http://$app:8000" -e PROFILE="$profile" /scripts/benchmark.js > "$out/summary.txt" 2>&1 || true
date -u +%s > "$out/end.txt"
kill $spid 2>/dev/null || true; pkill -f "docker stats --format" 2>/dev/null || true
echo "done $app $profile"
