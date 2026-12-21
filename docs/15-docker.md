# Phase 15 – Docker-Integration

Dateien: `docker-compose.yml`, `Dockerfile` (Pool), `cheetahcoin-node/Dockerfile` (Node), `.env.example`, `.dockerignore`.

> **Stand:** In der Entwicklungsumgebung gibt es **keinen Docker-Daemon und kein Netzwerk.** Es wurde **kein Image gebaut und kein Container gestartet.** Geprüft wurde: `docker compose config` (Compose-Datei ist gültig und löst sich korrekt auf), das Python-Packaging (`pip install` der drei Pakete in ein leeres Zielverzeichnis, danach Import aller Module), der Node-Entrypoint im Trockenlauf und das Frontend-Bauen mit esbuild. Der erste echte Bau ist eine Live-Prüfung (`LIVE-CHECKS.md`).

## Aufbau
| Dienst | Image | Aufgabe | Ports (Host) |
|---|---|---|---|
| `node` | `cheetahcoin-node/Dockerfile` (Cheetahcoin Core aus dem Quellcode, fester Commit geprüft) | Cheetahcoin-Core, RPC nur intern | 8537 (P2P) |
| `pool` | `Dockerfile` (mehrstufig: Node baut das Frontend, Python 3.12 läuft) | Stratum, API, Dashboard, SQLite | 9884 (Stratum), 8789 (Dashboard) |

Netze: `internal` (`internal: true`, kein Weg nach außen) trägt den RPC zwischen Pool und Node. `edge` trägt P2P und die veröffentlichten Ports. **Der RPC-Port 8536 wird nirgends veröffentlicht.** Die RPC-Zugangsdaten erzeugt der Node beim ersten Start zufällig (`/secrets/node-rpc.env`, Modus 0600, Passwort nie in der Konfiguration oder im Log); beide Container laufen mit UID 1500, damit sie die Datei teilen.

Volumes (überleben Updates und Neustarts): `node-data` (Blockchain), `pool-data` (Datenbank, Block-Journal, Sicherungen), `secrets`.

## Anforderungen aus dem Auftrag
| Anforderung | Umsetzung |
|---|---|
| Automatischer Neustart | `restart: unless-stopped` |
| Healthchecks | Node: `cheetahcoin-cli getblockchaininfo` (Warmup zählt als gesund); Pool: Abruf von `/api/health/live` |
| Begrenzte Logdateien | `json-file`, 10 MB × 3 je Container |
| Geringer RAM | `mem_limit` (Node 2 GB, Pool 512 MB, per `.env`), `DBCACHE_MB` 300 |
| Saubere Trennung | zwei Container, ein internes Netz, Nur-Lese-Dateisystem und `cap_drop: ALL` für den Pool |
| Persistenz | drei benannte Volumes |
| ARM64 und AMD64 | beide Basis-Images sind Multi-Arch; das Node-Image wird je Architektur nativ aus dem Quellcode gebaut (amd64 und arm64) |
| Sicheres Beenden | Node 120 s, Pool 30 s Wartezeit |

## Start
```
cp .env.example .env            # Werte anpassen; fuer den Bau CHTA_REPO und CHTA_COMMIT eintragen (Werte aus cheetahcoin-node/versions.env)
docker compose up -d --build
docker compose logs pool | tail                  # Dashboard hat kein Passwort
```
Dashboard: `http://<IP>:8789`. Die Node braucht für die erste Synchronisierung viele Stunden bis Tage (je nach Gerät); das Dashboard zeigt den Fortschritt. Der Pool gibt erst Jobs aus, wenn die Node synchron ist und eine Auszahladresse hinterlegt wurde.

## Mehrarchitektur-Bau
```
docker buildx build --platform linux/amd64,linux/arm64 -t <registry>/cheetahcoin-solo-pool:<version> --push .
docker buildx build --platform linux/amd64,linux/arm64 -t <registry>/cheetahcoin-solo-pool-node:<version> \
  --build-arg CHTA_REPO=... --build-arg CHTA_COMMIT=... --push cheetahcoin-node
```
Der Bau der Node dauert lange (Quellcode-Bau). Der automatisierte Bau über GitHub Actions (Workflow „Node-Image“, nativ je Architektur) steht in Phase 19. Mit Emulation (arm64 auf einem amd64-Rechner) wäre er sehr langsam: besser über GitHub oder auf dem Pi selbst bauen.

## Wichtig: Stratum-Port
Im Container lauscht der Pool immer auf **9884**. Den Port nach außen stellst du mit `STRATUM_PORT` in der `.env` ein. Die Einstellung „Stratum-Port" im Dashboard sollte in Docker auf 9884 bleiben (sonst stimmt die Port-Zuordnung nicht). Die Verbindungsseite zeigt über `PUBLIC_STRATUM_PORT` automatisch den Host-Port.

## Bekannte Grenzen
- Nicht gebaut, nicht gestartet (siehe oben). Mögliche Stolpersteine, die erst der echte Bau zeigt: Rechte auf den Volumes, Verhalten von `cap_drop: ALL` mit der gebauten Node, `read_only` im Pool.
- `uvicorn` und `fastapi` werden beim Bau per `pip` geholt (Versionsgrenzen in `backend/pyproject.toml`, nicht festgenagelt). Für reproduzierbare Releases sollte in Phase 19 eine Sperrdatei ergänzt werden.
- Die Frontend-Abhängigkeiten werden mit `npm install` geholt (keine `package-lock.json`, weil hier kein Netzwerk war). Auch das gehört in Phase 19.
- Die Node läuft ohne Wallet (`disablewallet=1`). Die Auszahladresse gehört deiner eigenen Wallet.
