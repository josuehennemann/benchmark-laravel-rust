#!/bin/sh
# Roda a bateria completa na mesma ordem dos testes publicados (~50 min),
# gera results/summary.json e os gráficos em images/.
set -eu
cd "$(dirname "$0")/.."
docker compose up -d mysql
docker compose --profile rust --profile octane --profile fpm build
for p in steady ramp; do
  for a in rust octane fpm; do scripts/run.sh "$a" "$p"; done
done
scripts/run.sh rust max
docker compose --profile rust --profile octane --profile fpm stop
# grava num temporário: se a análise falhar, o summary.json anterior fica intacto
python3 scripts/analyze.py results > results/summary.json.tmp
mv results/summary.json.tmp results/summary.json
python3 scripts/charts.py results/summary.json images
echo "resumo em results/summary.json, gráficos em images/"
