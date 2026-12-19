FROM --platform=$BUILDPLATFORM rust:1.100-trixie@sha256:197e079cca950a0a98a9f397bc58ba4a2f5880904437a92cd43c02bf42245401 AS builder

WORKDIR /app

ARG TARGETARCH

RUN apt-get update && \
  if [ "$TARGETARCH" = "arm64" ]; then \
  apt-get install -y --no-install-recommends gcc-aarch64-linux-gnu libc6-dev-arm64-cross && \
  rustup target add aarch64-unknown-linux-gnu; \
  elif [ "$TARGETARCH" = "amd64" ]; then \
  apt-get install -y --no-install-recommends gcc-x86-64-linux-gnu libc6-dev-amd64-cross && \
  rustup target add x86_64-unknown-linux-gnu; \
  fi

ENV CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_LINKER=x86_64-linux-gnu-gcc
ENV CC_x86_64_unknown_linux_gnu=x86_64-linux-gnu-gcc
ENV CXX_x86_64_unknown_linux_gnu=x86_64-linux-gnu-g++

ENV CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=aarch64-linux-gnu-gcc
ENV CC_aarch64_unknown_linux_gnu=aarch64-linux-gnu-gcc
ENV CXX_aarch64_unknown_linux_gnu=aarch64-linux-gnu-g++

RUN case "$TARGETARCH" in \
  arm64) echo aarch64-unknown-linux-gnu ;; \
  amd64) echo x86_64-unknown-linux-gnu ;; \
  esac > /rust-target

# Build dependencies against stub sources first, so this layer stays cached
# until Cargo.toml or Cargo.lock change.
COPY Cargo.toml Cargo.lock ./
RUN mkdir src && \
  echo 'fn main() {}' > src/main.rs && \
  touch src/lib.rs && \
  cargo build --release --locked --target "$(cat /rust-target)" && \
  rm -rf src

COPY src ./src

# COPY keeps the checkout mtimes, which are older than the stub build, so touch
# the sources to make cargo rebuild the crate itself.
RUN touch src/*.rs && \
  cargo build --release --locked --target "$(cat /rust-target)" && \
  cp "target/$(cat /rust-target)/release/zero-mqtt-graphql" /app/zero-mqtt-graphql

FROM debian:trixie-slim@sha256:353279db7fe205451ab3aaf24621c31ce51c344b72fc8a1e9e8003dc03833747 AS runtime

RUN apt-get update && \
  apt-get install -y --no-install-recommends ca-certificates && \
  rm -rf /var/lib/apt/lists/* && \
  groupadd -g 1001 app && \
  useradd -r -u 1001 -g app app

WORKDIR /app

COPY --from=builder /app/zero-mqtt-graphql /usr/local/bin/zero-mqtt-graphql

# The committed AsyncAPI specs (specs/, `just generate_specs`), placed into the
# build context by CI before building (ci_mqtt_graphql.yaml).
COPY --chown=1001:1001 specs/ /app/specs/

USER 1001

ENTRYPOINT ["zero-mqtt-graphql"]
CMD ["serve", "--spec-dir", "/app/specs"]
