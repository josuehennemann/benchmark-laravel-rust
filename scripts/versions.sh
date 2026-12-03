#!/bin/sh
# Mostra as versões e o tamanho das imagens usadas (depois do build do compose).
set -u
docker version --format 'Docker {{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}'
docker images --format '{{.Repository}} {{.Size}}' | grep lrbench
docker run --rm lrbench-octane sh -c 'php -v | head -1; frankenphp version; php artisan --version'
docker run --rm lrbench-fpm sh -c 'php -v | head -1; nginx -v 2>&1; php artisan --version'
docker run --rm lrbench-rust sh -c 'ls -la /usr/local/bin/chirper-laravel-rust'
docker run --rm rust:1.99.1-slim-trixie rustc --version
docker run --rm mysql:8.4 mysqld --version
docker run --rm grafana/k6:latest version
