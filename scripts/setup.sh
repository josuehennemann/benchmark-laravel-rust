#!/bin/sh
# Clona o repositório oficial do benchmark no commit usado nos testes e aplica
# o patch do script k6 (sem exigência de gzip, rampa de 10 min, perfil "max").
set -eu
cd "$(dirname "$0")/.."
OFFICIAL=https://github.com/laravel/laravel-framework-benchmarking-2026.git
COMMIT=c506879610e97635bfc5c197125fce49c95023a2
if [ ! -d repo/.git ]; then
  git clone "$OFFICIAL" repo
fi
git -C repo checkout --quiet "$COMMIT"
if git -C repo apply --check ../k6/benchmark.patch 2>/dev/null; then
  git -C repo apply ../k6/benchmark.patch
  echo "patch do k6 aplicado"
else
  echo "patch do k6 já aplicado (ou repo alterado): conferir repo/k6/benchmark.js"
fi
