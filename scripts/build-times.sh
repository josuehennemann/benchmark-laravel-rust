#!/bin/sh
# Mede o tempo de build do Laravel Rust e do composer install, como no artigo.
# Requer scripts/setup.sh e a imagem lrbench-octane (docker compose --profile octane build).
# Grava results/build-times.txt (milissegundos).
set -eu
cd "$(dirname "$0")/.."
docker compose --profile rust stop rust >/dev/null 2>&1 || true
docker run --rm --name lrbench-buildtime -v "$PWD/repo/laravel-rust:/src:ro" rust:1.99.1-slim-trixie sh -c '
apt-get update -qq >/dev/null && apt-get install -y -qq pkg-config libssl-dev >/dev/null 2>&1
cp -R /src /app && cd /app && cargo fetch --locked -q
t(){ s=$(date +%s%N); "$@" >/dev/null 2>&1; e=$(date +%s%N); echo $(( (e-s)/1000000 )); }
# release a frio, com as dependências já baixadas
echo "cold_release_ms $(t cargo build --release --locked)"
# incremental em release: uma rota nova
sed -i "s#route.get(\"/chirps\", chirps::index);#route.get(\"/chirps\", chirps::index);\n    route.get(\"/foo\", async || laravel::http::StatusCode::OK);#" src/routes/api.rs
echo "incremental_release_ms $(t cargo build --release --locked)"
# debug a frio (perfil separado) e incremental em debug: muda o caminho da rota nova
echo "cold_debug_ms $(t cargo build --locked)"
sed -i "s#/foo#/bar#" src/routes/api.rs
echo "incremental_debug_ms $(t cargo build --locked)"
' 2>&1 | tail -5 > results/build-times.txt
# composer install sem vendor e sem cache, com download
docker run --rm -v "$PWD/repo/laravel-php:/src:ro" lrbench-octane sh -c 'cp -R /src /tmp/p && cd /tmp/p && rm -rf vendor && composer clear-cache -q; s=$(date +%s%N); composer install --no-dev --prefer-dist --optimize-autoloader --no-interaction -q; e=$(date +%s%N); echo "composer_cold_ms $(( (e-s)/1000000 ))"' >> results/build-times.txt 2>&1
cat results/build-times.txt
