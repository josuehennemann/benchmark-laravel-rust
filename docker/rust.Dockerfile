FROM rust:1.99.1-slim-trixie AS build
RUN apt-get update && apt-get install -y --no-install-recommends pkg-config libssl-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY laravel-rust/ .
RUN cargo build --release --locked && strip target/release/chirper-laravel-rust

FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libssl3t64 curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /app/target/release/chirper-laravel-rust /usr/local/bin/
EXPOSE 8000
CMD ["sh","-c","chirper-laravel-rust migrate --force && exec chirper-laravel-rust serve --host 0.0.0.0 --port 8000"]
