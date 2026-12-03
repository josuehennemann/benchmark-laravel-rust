# Benchmark: Laravel Rust vs Laravel PHP (Octane e PHP-FPM)

Dados e scripts do artigo **[Laravel Rust vs Laravel PHP: benchmark de CPU e memória com a mesma aplicação](https://hennemanntech.com/development/laravel-rust-vs-laravel-php-benchmark/)**, da Hennemann Tech.

A mesma API JSON roda em três variantes, cada uma num container com **1 vCPU e 4 GiB**:

| Variante | Stack | Configuração |
| --- | --- | --- |
| Laravel Rust | laravel-rust 0.1.0, Rust 1.99.1, binário release (`lto = "thin"`, `codegen-units = 1`) | Pool de 20 conexões MySQL, como no benchmark oficial |
| Laravel PHP · Octane | Laravel 13.42, PHP 8.5.13 (ZTS), Octane com FrankenPHP 1.14.1 | 4 workers, como no benchmark oficial; OPcache com JIT |
| Laravel PHP · FPM | Laravel 13.42, PHP 8.5.13 (NTS), PHP-FPM e nginx 1.26 no mesmo container | `pm = static` com 8 processos; OPcache com JIT; `config:cache` e `route:cache` |

O código das aplicações vem do repositório público do benchmark oficial do Laravel, [laravel/laravel-framework-benchmarking-2026](https://github.com/laravel/laravel-framework-benchmarking-2026), no commit [`c506879`](https://github.com/laravel/laravel-framework-benchmarking-2026/commit/c506879610e97635bfc5c197125fce49c95023a2), sem alterações. Este repositório não copia esse código: o `scripts/setup.sh` clona o repositório oficial nesse commit.

## Resultados

![CPU a 50 req/s](images/cpu-50rps.svg)

![Memória a 50 req/s](images/memoria-50rps.svg)

![Vazão máxima sem erro](images/vazao-maxima.svg)

![Rampa de 1 a 2.000 req/s](images/rampa-2000rps.svg)

### Repouso (após 4 requisições de aquecimento e 20 s parado)

| Variante | Memória | CPU |
| --- | ---: | ---: |
| Laravel Rust | 6,8 MiB | 0,01% |
| Laravel PHP · Octane | 128,7 MiB | 0,71% |
| Laravel PHP · FPM | 64,0 MiB | 0,01% |

### Carga estável: 50 req/s por 5 minutos

| Variante | CPU média | CPU por requisição | Memória máx. | p50 | p95 | p99 | Falhas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Laravel Rust | 4,5% | 0,9 ms | 14,4 MiB | 1,7 ms | 3,9 ms | 6,9 ms | 0 |
| Laravel PHP · Octane | 29,0% | 5,8 ms | 154,3 MiB | 7,5 ms | 17,7 ms | 28,0 ms | 0 |
| Laravel PHP · FPM | 31,5% | 6,3 ms | 67,2 MiB | 7,4 ms | 10,8 ms | 12,6 ms | 0 |

CPU em porcentagem de um núcleo (100% = o limite de 1 vCPU). CPU por requisição = CPU média × 10 ms ÷ 50 req/s.

### Rampa: de 1 a 2.000 req/s em 10 minutos

| Variante | Melhor janela de 10 s sem falha | Requisições OK | Falhas | Memória máx. |
| --- | ---: | ---: | ---: | ---: |
| Laravel Rust | 1.953 req/s | 599.897 | 0 | 58,8 MiB |
| Laravel PHP · Octane | 287 req/s | 87.175 | 79.062 | 303,1 MiB |
| Laravel PHP · FPM | 187 req/s | 9.090 | 156.123 | 119,2 MiB |

As falhas são quase todas timeout de 5 s do k6. A evolução minuto a minuto está em `results/summary.json` (campo `per_minute`).

### Saturação do Laravel Rust: de 1 a 8.000 req/s em 5 minutos

Melhor janela sem falha: **2.891 req/s**, com a CPU no teto de 1 vCPU, memória máxima de 169,4 MiB e o MySQL em 35% de CPU média. Nenhuma falha HTTP: acima disso as requisições esperam na fila (p50 de 438 ms, p95 de 877 ms) e o k6 deixa de iniciar parte das iterações por falta de usuários virtuais.

### Build

| Medida | Laravel Rust | Laravel PHP |
| --- | --- | --- |
| Build a frio | 2 min 30 s (`cargo build --release`, dependências já baixadas) | 4,9 s (`composer install --no-dev`, sem cache, com download) |
| Build incremental | 39 s em release (uma rota nova); 12,9 s em debug (caminho de uma rota alterado) | sem compilação |
| Artefato | binário de 22,5 MiB; imagem final de 199 MB | imagem de 933 MB (Octane) ou 806 MB (FPM) |

Os tempos em milissegundos estão em `results/build-times.txt`, gerado por `scripts/build-times.sh`. As compilações rodaram num container Linux com até 10 núcleos; o build de debug a frio levou 77 s. Tamanhos de imagem e versões vêm de `scripts/versions.sh`.

## Ambiente

- **Máquina:** Apple M5 com 10 núcleos e 16 GB, Docker 29.6 com Linux arm64. Tudo numa única máquina, em containers temporários.
- **Banco:** MySQL 8.4.13 num container próprio, sem limite de CPU, com um banco separado para cada variante (`initdb/01.sql`).
- **Carga:** k6 2.4.0 em container na mesma rede Docker, com o script do repositório oficial: 50% feed, 20% página seguinte, 10% página anterior e 20% detalhe, timeout de 5 s e limite de 1.500 usuários virtuais.
- **Medição de recursos:** `docker stats` a cada ~1 s durante cada execução. A memória é a do cgroup do container, que no FPM inclui o nginx.
- **Isolamento:** só uma variante fica no ar por vez; as outras são paradas antes de cada execução.

### Diferenças em relação ao benchmark oficial

O teste oficial roda no Laravel Cloud, com o gzip feito pela borda. Aqui não há proxy na frente, então o `k6/benchmark.patch` muda o script do k6 em três pontos:

1. remove a exigência de resposta com gzip;
2. reduz a rampa de 20 para 10 minutos;
3. acrescenta o perfil `max` (1 a 8.000 req/s em 5 minutos), usado só no Laravel Rust.

A vazão segue a regra do repositório oficial: a maior janela de 10 segundos sem nenhuma falha HTTP.

As execuções do PHP-FPM foram refeitas depois de corrigir o `HTTP_HOST` no nginx (ver abaixo): na primeira rodada, os links de paginação saíam sem a porta. Os resultados publicados são os da segunda rodada; Rust e Octane não foram afetados.

## Como reproduzir

Requisitos: Docker com Compose, `git`, `perl` e Python 3. A bateria completa leva cerca de 50 minutos.

```sh
git clone https://github.com/josuehennemann/benchmark-laravel-rust.git
cd benchmark-laravel-rust
scripts/setup.sh       # clona o repo oficial em ./repo (commit c506879) e aplica o patch do k6
scripts/run-all.sh     # build das imagens, 7 execuções, results/summary.json e images/
scripts/build-times.sh # tempos de build (opcional, ~5 min)
scripts/versions.sh    # versões e tamanho das imagens
```

Para rodar uma execução isolada:

```sh
docker compose up -d mysql
scripts/run.sh rust steady     # app: rust | octane | fpm   perfil: steady | ramp | max
```

O resumo (`scripts/analyze.py`) só roda depois que todas as pastas em `results/` tiverem o `samples.json.gz`, ou seja, depois da bateria completa.

Cada execução grava em `results/<app>-<perfil>/`:

| Arquivo | Conteúdo |
| --- | --- |
| `idle.txt` | `docker stats` em repouso, antes da carga |
| `stats.csv` | `timestamp,container,CPU%,memória` a cada ~1 s durante a carga |
| `start.txt` / `end.txt` | início e fim da carga (epoch UTC) |
| `summary.txt` | resumo do k6 |
| `samples.json.gz` | cada requisição medida pelo k6 (não versionado: até 85 MB por execução) |

O `scripts/analyze.py` lê esses arquivos e calcula a melhor janela de vazão, os percentis de latência, CPU e memória. Para o perfil `steady` e `max`, a latência é a da janela de 10 s com mais requisições; para a `ramp`, a da melhor janela sem falha. Os resultados publicados aqui estão em `results/summary.json`, e os gráficos saem dele com `python3 scripts/charts.py results/summary.json images`.

Cuidados ao rodar:

- Feche o que puder na máquina: outros containers e processos disputam CPU com o MySQL e o k6, que não têm limite.
- O `serve` do Laravel Rust escuta em `127.0.0.1` por padrão; dentro de container é preciso `--host 0.0.0.0`. Em produção, o middleware de hosts confiáveis só aceita o host do `APP_URL`: qualquer outro devolve 400.
- O `fastcgi_params` do nginx no Debian 13 define `HTTP_HOST` como `$host`, que descarta a porta, e os links de paginação do Laravel saem errados. O `docker/nginx.conf` corrige com `fastcgi_param HTTP_HOST $http_host;`.
- O `APP_KEY` do `compose.yml` é uma chave descartável, só para o teste.
- As imagens base usam tags que avançam (`dunglas/frankenphp:1-php8.5-trixie`, `php:8.5-fpm-trixie`, `mysql:8.4`, `grafana/k6:latest`). Para fixar exatamente as versões acima, troque por digests.

## Limites do teste

- **Só leitura.** As duas rotas só leem; com gravações, o banco pesa mais e a diferença entre frameworks tende a encolher.
- **Sem autenticação, sessão nem validação de entrada.**
- **Aplicação pequena.** Duas rotas e 200 registros cabem inteiros no cache do MySQL.
- **Sem ajuste fino.** Configurações do benchmark oficial (4 workers no Octane, pool de 20 no Rust) e um FPM com 8 processos.
- **Uma execução por cenário.** Para decidir infraestrutura, repita e olhe a variação.
- **Sem rede nem TLS** entre k6, aplicação e banco: a latência absoluta reflete isso, não o framework.

## Estrutura

```
compose.yml          MySQL + as três variantes (profiles rust, octane, fpm), limite de 1 vCPU / 4 GiB
docker/              Dockerfiles e configs de PHP-FPM, nginx e OPcache
initdb/01.sql        um banco por variante
k6/benchmark.patch   mudanças no script k6 oficial
scripts/setup.sh     clona o repositório oficial e aplica o patch
scripts/run.sh       uma execução (app × perfil)
scripts/run-all.sh   a bateria completa
scripts/analyze.py   resume as execuções em JSON
scripts/charts.py    gera os gráficos de images/ a partir do summary.json
scripts/build-times.sh  tempos de build do Rust e do composer
scripts/versions.sh  versões e tamanho das imagens
results/             resultados publicados no artigo
images/              gráficos do README
```

## Licença

[MIT](LICENSE), para os arquivos deste repositório. O código das aplicações testadas pertence ao [repositório oficial do Laravel](https://github.com/laravel/laravel-framework-benchmarking-2026) e não está incluído aqui.
