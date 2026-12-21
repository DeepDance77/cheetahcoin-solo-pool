# Cheetahcoin Core (CHTA, MIT), aus dem Quellcode gebaut. Wir kennen keine verifizierbaren fertigen Binaries fuer arm64.
# Quelle und fester Commit stehen in cheetahcoin-node/versions.env (Pflicht-Build-Argumente CHTA_REPO und CHTA_COMMIT). Falscher Commit = Abbruch.
# Der Quellcode ist alt (Bitcoin-Core-Familie um 0.13). Deshalb Debian 10 (buster) mit OpenSSL 1.1, Boost 1.67 und GCC 8 statt neuerer Versionen (mit Boost 1.74 aus Debian 11 bricht `miner.cpp` ab: gemessen im ersten CI-Lauf).
# Der Bau dauert lange. GitHub Actions baut jede Architektur auf einem NATIVEN Runner (kein Emulator).
# Auf dem Raspberry Pi 5 NOCH NICHT geprueft. Ob der Bau gelingt, zeigt erst der Lauf "Node-Image".

FROM debian:buster-slim AS build
ARG CHTA_REPO
ARG CHTA_COMMIT
# NUR fuer den Regtest-Test im CI (CHTA_REGTEST_EASY=1): leichtere Regtest-Genesis, siehe unten. Im Produktions-Image immer 0.
ARG CHTA_REGTEST_EASY=0
# Debian 10 ist am Ende der Laufzeit (auch LTS): Die Paketquellen liegen nur noch im Archiv. Die Signaturen werden weiter geprueft,
# nur die Ablaufpruefung der Release-Datei ist aus (das Archiv wird nicht mehr neu signiert).
RUN set -eux; \
    printf 'deb http://archive.debian.org/debian buster main\ndeb http://archive.debian.org/debian-security buster/updates main\n' > /etc/apt/sources.list; \
    echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99archive
RUN set -eux; \
    test -n "${CHTA_REPO}" && test -n "${CHTA_COMMIT}"; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates git build-essential libtool autotools-dev automake pkg-config \
      bsdmainutils patch python3 libssl-dev libevent-dev libboost-system-dev libboost-filesystem-dev libboost-chrono-dev \
      libboost-program-options-dev libboost-test-dev libboost-thread-dev; \
    rm -rf /var/lib/apt/lists/*
RUN set -eux; \
    mkdir /src; cd /src; git init -q; git remote add origin "${CHTA_REPO}"; \
    git fetch -q --depth 1 origin "${CHTA_COMMIT}"; git checkout -q FETCH_HEAD; \
    test "$(git rev-parse HEAD)" = "${CHTA_COMMIT}"
# Einziger Eingriff in den Quellcode: an sieben Funktionen (Vergleichsfunktionen und ihre Hilfsfunktion) (miner.h, txmempool.h) wird das Wort `const` ergaenzt. Ohne das kompiliert
# der alte Code mit der Boost-multi_index-Bibliothek dieser Debian-Version nicht (Fehler in miner.cpp, im ersten CI-Lauf gemessen).
# Keine Verhaltensaenderung (nach unserer Kenntnis ist das dieselbe Korrektur, die Bitcoin Core spaeter selbst gemacht hat; nicht nachgeprueft). Die Datei steht im Repository (const-comparators.patch).
COPY const-comparators.patch /tmp/const-comparators.patch
RUN set -eux; cd /src; patch -p1 < /tmp/const-comparators.patch; git diff --stat
# Nur Test-Image (CHTA_REGTEST_EASY=1): Das Regtest von Cheetahcoin startet mit Schwierigkeit 1 (Genesis nBits 0x1d00ffff, bis Hoehe 20 bleibt sie so);
# `generatetoaddress` schafft das auf einem CPU nicht in sinnvoller Zeit (im CI gemessen). Der Patch aendert NUR die Regtest-Genesis
# (nBits 0x207fffff, Nonce 0, passender Hash). Mainnet, Testnet und der gesamte Konsens-Code bleiben unveraendert.
COPY regtest-easy-genesis.patch /tmp/regtest-easy-genesis.patch
RUN set -eux; cd /src; if [ "${CHTA_REGTEST_EASY}" = "1" ]; then patch -p1 < /tmp/regtest-easy-genesis.patch; echo "REGTEST-EASY aktiv"; fi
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

FROM debian:buster-slim
# Debian 10 ist am Ende der Laufzeit (auch LTS): Die Paketquellen liegen nur noch im Archiv. Die Signaturen werden weiter geprueft,
# nur die Ablaufpruefung der Release-Datei ist aus (das Archiv wird nicht mehr neu signiert).
RUN set -eux; \
    printf 'deb http://archive.debian.org/debian buster main\ndeb http://archive.debian.org/debian-security buster/updates main\n' > /etc/apt/sources.list; \
    echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99archive
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates tini openssl libatomic1 libssl1.1 \
      libevent-2.1-6 libevent-pthreads-2.1-6 libboost-system1.67.0 libboost-filesystem1.67.0 libboost-chrono1.67.0 \
      libboost-program-options1.67.0 libboost-thread1.67.0; \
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
