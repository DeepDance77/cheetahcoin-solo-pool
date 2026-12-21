# Cheetahcoin Core (CHTA, MIT), aus dem Quellcode gebaut. Wir kennen keine verifizierbaren fertigen Binaries fuer arm64.
# Quelle und fester Commit stehen in cheetahcoin-node/versions.env (Pflicht-Build-Argumente CHTA_REPO und CHTA_COMMIT). Falscher Commit = Abbruch.
# Der Quellcode ist alt (Bitcoin-Core-Familie um 0.13). Deshalb Debian 11 (bullseye) mit OpenSSL 1.1 und Boost 1.74 statt neuerer Versionen.
# Der Bau dauert lange. GitHub Actions baut jede Architektur auf einem NATIVEN Runner (kein Emulator).
# Auf dem Raspberry Pi 5 NOCH NICHT geprueft. Ob der Bau gelingt, zeigt erst der Lauf "Node-Image".

FROM debian:bullseye-slim AS build
ARG CHTA_REPO
ARG CHTA_COMMIT
# Debian 11 ist am Ende der Laufzeit (auch LTS): Die Paketquellen liegen nur noch im Archiv. Die Signaturen werden weiter geprueft,
# nur die Ablaufpruefung der Release-Datei ist aus (das Archiv wird nicht mehr neu signiert).
RUN set -eux; \
    printf 'deb http://archive.debian.org/debian bullseye main\ndeb http://archive.debian.org/debian-security bullseye-security main\n' > /etc/apt/sources.list; \
    echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99archive
RUN set -eux; \
    test -n "${CHTA_REPO}" && test -n "${CHTA_COMMIT}"; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates git build-essential libtool autotools-dev automake pkg-config \
      bsdmainutils python3 libssl-dev libevent-dev libboost-system-dev libboost-filesystem-dev libboost-chrono-dev \
      libboost-program-options-dev libboost-test-dev libboost-thread-dev; \
    rm -rf /var/lib/apt/lists/*
RUN set -eux; \
    mkdir /src; cd /src; git init -q; git remote add origin "${CHTA_REPO}"; \
    git fetch -q --depth 1 origin "${CHTA_COMMIT}"; git checkout -q FETCH_HEAD; \
    test "$(git rev-parse HEAD)" = "${CHTA_COMMIT}"
# Ohne Wallet, GUI, Tests, Benchmarks, UPnP und ZMQ: nur Daemon und CLI. -g0 spart Speicher und Platz.
RUN set -eux; cd /src; \
    ./autogen.sh; \
    ./configure --disable-wallet --with-gui=no --disable-tests --disable-bench --with-miniupnpc=no --disable-zmq \
      --without-libs CXXFLAGS="-O2 -g0"; \
    make -j"$(nproc)"; \
    for b in cheetahcoind cheetahcoin-cli; do \
      strip "src/$b"; install -m 0755 "src/$b" "/usr/local/bin/$b"; \
    done; \
    /usr/local/bin/cheetahcoind --version | head -n 3

FROM debian:bullseye-slim
# Debian 11 ist am Ende der Laufzeit (auch LTS): Die Paketquellen liegen nur noch im Archiv. Die Signaturen werden weiter geprueft,
# nur die Ablaufpruefung der Release-Datei ist aus (das Archiv wird nicht mehr neu signiert).
RUN set -eux; \
    printf 'deb http://archive.debian.org/debian bullseye main\ndeb http://archive.debian.org/debian-security bullseye-security main\n' > /etc/apt/sources.list; \
    echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99archive
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates tini openssl libatomic1 libssl1.1 \
      libevent-2.1-7 libevent-pthreads-2.1-7 libboost-system1.74.0 libboost-filesystem1.74.0 libboost-chrono1.74.0 \
      libboost-program-options1.74.0 libboost-thread1.74.0; \
    rm -rf /var/lib/apt/lists/*
COPY --from=build /usr/local/bin/cheetahcoind /usr/local/bin/cheetahcoin-cli /usr/local/bin/
RUN (ldd /usr/local/bin/cheetahcoind | grep -i "not found" && exit 1 || true)

# Gleiche UID/GID in allen Containern, damit /secrets (0600) gemeinsam lesbar ist.
RUN groupadd -g 1500 chta && useradd -u 1500 -g 1500 -m chta \
    && mkdir -p /data /secrets && chown 1500:1500 /data /secrets

COPY --chmod=0755 entrypoint.sh /usr/local/bin/entrypoint.sh
COPY --chmod=0755 healthcheck.sh /usr/local/bin/healthcheck.sh

USER chta
VOLUME ["/data", "/secrets"]
# P2P 8537 (Mainnet). RPC 8536 wird NIE veroeffentlicht.
EXPOSE 8537
HEALTHCHECK --interval=60s --timeout=20s --start-period=600s --retries=5 CMD ["/usr/local/bin/healthcheck.sh"]
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/entrypoint.sh"]
