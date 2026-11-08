# Deploying laoshi on the ThinkCentre

Target: `https://laoshi.apocrypha.ro`, through the existing Cloudflare Tunnel, behind Cloudflare Access.
The container publishes no host port. Only `cloudflared` reaches it, over a Docker network.

These steps need your Cloudflare and DeepSeek accounts, so they are manual.

## 1. DeepSeek

1. Create an API key at platform.deepseek.com.
2. Set a hard spend limit. DeepSeek is prepaid: only top up a small amount, and turn off auto top-up.
   Normal use costs cents per month. The Settings page shows an estimate.

## 2. Cloudflare Access (do this before the tunnel route)

1. Zero Trust → Access → Applications → Add → **Self-hosted**.
   - Application domain: `laoshi.apocrypha.ro`
   - Session duration: whatever you like (for example 1 month).
2. Add a policy: Action **Allow**, Include → **Emails** → your email address. No other rules.
3. Save. On the application's overview, copy the **Application Audience (AUD) tag**.
4. Note your team domain, for example `yourteam.cloudflareaccess.com`
   (Zero Trust → Settings → Custom pages).

## 3. Configure and start the app

On the ThinkCentre:

```bash
git clone <this repo> laoshi && cd laoshi
cp .env.example .env
nano .env    # DEEPSEEK_API_KEY, CF_ACCESS_TEAM_DOMAIN, CF_ACCESS_AUD, CF_ACCESS_EMAIL, CLOUDFLARED_NETWORK
```

`CLOUDFLARED_NETWORK` is the Docker network your `cloudflared` container is on.
Find it with `docker inspect cloudflared --format '{{json .NetworkSettings.Networks}}'`.
If cloudflared has no user-defined network yet, create one and attach it:

```bash
docker network create cloudflared
docker network connect cloudflared cloudflared
```

Then:

```bash
docker compose up -d --build
docker compose logs -f laoshi
```

The first start downloads the speech models (about 1.3 GB) into the `laoshi-models` volume.
Wait for `voice ready in ...s`. Later starts load them from the volume in about 20 seconds.

## 4. Tunnel route

In the tunnel's configuration (dashboard: Networks → Tunnels → your tunnel → Public hostname),
add `laoshi.apocrypha.ro` → service `http://laoshi:8000`.

Open `https://laoshi.apocrypha.ro` on your phone. Cloudflare asks for your email and a code, then the app loads.

## 5. Checks

- Without Access, the app must refuse requests. From another container on the same network:
  `curl -s -o /dev/null -w '%{http_code}' http://laoshi:8000/` should print `403`.
- `/health` is open (for monitoring). It returns `{"status":"ok","db":"ok","voice":"ready"}`.
- Settings page → "Back up now" writes a file to the `laoshi-backups` volume.

## Monitoring (Prometheus / Grafana)

`/health` returns 200 when the database answers, and 503 otherwise. Probe it with the blackbox exporter
from a container on the `laoshi` or `cloudflared` network: `http://laoshi:8000/health`.
The `voice` field is `loading`, `ready`, `off` or `error`.

## Backups

- Every night at 03:00 (TZ), the app writes `laoshi-YYYYMMDD.db` to `/backups` (the `laoshi-backups` volume)
  and keeps 14. It uses SQLite's online backup API and runs an integrity check.
- Copy them off the box with your normal backup tool. The volume path is
  `docker volume inspect laoshi_laoshi-backups --format '{{ .Mountpoint }}'`.
- Restore: stop the app, copy a backup over `/data/laoshi.db` in the `laoshi-data` volume,
  delete `laoshi.db-wal` and `laoshi.db-shm` next to it, then start the app.

## Updating

```bash
git pull && docker compose up -d --build
```

Database migrations run automatically on start.

## Latency check (plan target: under 4 s from release to the start of audio)

Each voice turn logs a line like:

```
timing voice turn session=3 convert=44ms stt=210ms llm=1450ms total_to_text=1750ms
timing tts key=turn-57 chars=14 1180ms
```

The chat page also shows "Audio started X.Xs after release". If TTS is too slow on the ThinkCentre,
try `LAOSHI_TORCH_THREADS` set to the number of physical cores. You can also swap the engine behind
`TextToSpeech` (`app/speech/base.py`).
